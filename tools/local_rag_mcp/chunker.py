"""Header-aware Markdown chunker with YAML frontmatter and zero-cost contextual breadcrumbs."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

HEADING_RE = re.compile(r"^(#{1,3})\s+(.*?)(?:\s+\{#([A-Za-z0-9_.:-]+)\})?\s*$")
ANCHOR_RE = re.compile(r"(?:\{#([A-Za-z0-9_.:-]+)\}|\[anchor:([A-Za-z0-9_.:-]+)\])")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\[(])")

TARGET_CHUNK_CHARS = 1800  # ~450 tokens
OVERLAP_CHARS = 240        # ~60 tokens
ATOMIC_MAX_CHARS = 4000    # ~1,000 tokens for tables / display math


@dataclass
class ParsedDocument:
    doc_id: str
    file_path: str
    citation_key: str
    title: str
    doi: str
    year: int | None
    evidence_tier: str
    kind: str
    status: str
    domain_tags: list[str]
    key_entities: list[str]
    file_sha256: str
    chunks: list[ChunkRecord] = field(default_factory=list)


@dataclass
class ChunkRecord:
    chunk_index: int
    section_breadcrumb: str
    anchor_id: str
    start_line: int
    end_line: int
    chunk_sha256: str
    contextualized_text: str
    raw_text: str


def _infer_defaults_from_path(rel_path: str) -> tuple[str, str]:
    norm = rel_path.replace("\\", "/").lower()
    if "negative_results" in norm:
        return "internal_empirical", "negative_result"
    if "lessons_learned" in norm:
        return "internal_empirical", "lesson_learned"
    if "decisions" in norm:
        return "internal_empirical", "adr"
    if "datasets_meta" in norm:
        return "internal_empirical", "dataset_meta"
    return "peer_reviewed", "reference"


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, int]:
    """Return (frontmatter_dict, body_text, body_start_line_1based)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text, 1
    raw_fm = "\n".join(lines[1:end_idx])
    try:
        parsed = yaml.safe_load(raw_fm) or {}
        if not isinstance(parsed, dict):
            parsed = {}
    except Exception:
        parsed = {}
    body = "\n".join(lines[end_idx + 1 :])
    return parsed, body, end_idx + 2


def _as_str_list(val: Any) -> list[str]:
    if isinstance(val, list):
        return [str(v).strip() for v in val if str(v).strip()]
    if isinstance(val, str) and val.strip():
        return [s.strip() for s in val.split(",") if s.strip()]
    return []


def _extract_anchor(text: str, heading_anchor: str = "") -> str:
    if heading_anchor:
        return heading_anchor
    m = ANCHOR_RE.search(text)
    if m:
        return m.group(1) or m.group(2) or ""
    return ""


def _split_blocks(section_lines: list[tuple[int, str]]) -> list[tuple[int, int, str, bool]]:
    """Group section lines into atomic blocks (tables, fenced code, $$ math, paragraphs).

    Returns list of (start_line, end_line, block_text, is_atomic).
    """
    blocks: list[tuple[int, int, str, bool]] = []
    i = 0
    n = len(section_lines)
    while i < n:
        ln, text = section_lines[i]
        stripped = text.strip()
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            start_ln = ln
            buf = [text]
            i += 1
            while i < n:
                buf.append(section_lines[i][1])
                if section_lines[i][1].strip().startswith("```"):
                    i += 1
                    break
                i += 1
            end_ln = section_lines[i - 1][0]
            blocks.append((start_ln, end_ln, "\n".join(buf), True))
            continue

        # Display math block $$ ... $$
        if stripped.startswith("$$"):
            start_ln = ln
            buf = [text]
            if stripped == "$$" or not stripped.endswith("$$") or len(stripped) == 2:
                i += 1
                while i < n:
                    buf.append(section_lines[i][1])
                    if section_lines[i][1].strip().endswith("$$"):
                        i += 1
                        break
                    i += 1
            else:
                i += 1
            end_ln = section_lines[i - 1][0]
            blocks.append((start_ln, end_ln, "\n".join(buf), True))
            continue

        # Markdown table block
        if stripped.startswith("|") and "|" in stripped[1:]:
            start_ln = ln
            buf = [text]
            i += 1
            while i < n and section_lines[i][1].strip().startswith("|"):
                buf.append(section_lines[i][1])
                i += 1
            end_ln = section_lines[i - 1][0]
            blocks.append((start_ln, end_ln, "\n".join(buf), True))
            continue

        # Regular paragraph / bullet run
        start_ln = ln
        buf = [text]
        i += 1
        while i < n:
            nxt = section_lines[i][1].strip()
            if not nxt or nxt.startswith("```") or nxt.startswith("$$") or (nxt.startswith("|") and "|" in nxt[1:]):
                break
            buf.append(section_lines[i][1])
            i += 1
        end_ln = section_lines[i - 1][0]
        blocks.append((start_ln, end_ln, "\n".join(buf), False))

    return blocks


def _split_long_prose(start_ln: int, end_ln: int, text: str) -> list[tuple[int, int, str]]:
    """Split oversized prose block on sentence boundaries with overlap."""
    if len(text) <= TARGET_CHUNK_CHARS:
        return [(start_ln, end_ln, text)]
    sentences = SENTENCE_SPLIT_RE.split(text)
    if len(sentences) <= 1:
        # Fallback character window
        out: list[tuple[int, int, str]] = []
        pos = 0
        step = max(TARGET_CHUNK_CHARS - OVERLAP_CHARS, 400)
        while pos < len(text):
            out.append((start_ln, end_ln, text[pos : pos + TARGET_CHUNK_CHARS]))
            if pos + TARGET_CHUNK_CHARS >= len(text):
                break
            pos += step
        return out

    chunks: list[tuple[int, int, str]] = []
    cur: list[str] = []
    cur_len = 0
    for sent in sentences:
        if cur and cur_len + len(sent) + 1 > TARGET_CHUNK_CHARS:
            joined = " ".join(cur)
            chunks.append((start_ln, end_ln, joined))
            # Retain trailing overlap sentences
            ov: list[str] = []
            ov_len = 0
            for prev in reversed(cur):
                if ov_len + len(prev) > OVERLAP_CHARS and ov:
                    break
                ov.insert(0, prev)
                ov_len += len(prev) + 1
            cur = ov
            cur_len = sum(len(s) + 1 for s in cur)
        cur.append(sent)
        cur_len += len(sent) + 1
    if cur:
        chunks.append((start_ln, end_ln, " ".join(cur)))
    return chunks


def _pack_section_blocks(
    blocks: list[tuple[int, int, str, bool]],
) -> list[tuple[int, int, str]]:
    packed: list[tuple[int, int, str]] = []
    cur_texts: list[str] = []
    cur_start: int | None = None
    cur_end: int | None = None
    cur_len = 0

    def flush() -> None:
        nonlocal cur_texts, cur_start, cur_end, cur_len
        if cur_texts and cur_start is not None and cur_end is not None:
            packed.append((cur_start, cur_end, "\n\n".join(cur_texts)))
        cur_texts = []
        cur_start = None
        cur_end = None
        cur_len = 0

    for b_start, b_end, b_text, is_atomic in blocks:
        if is_atomic and len(b_text) <= ATOMIC_MAX_CHARS:
            if cur_len + len(b_text) + 2 > TARGET_CHUNK_CHARS and cur_texts:
                flush()
            if cur_start is None:
                cur_start = b_start
            cur_end = b_end
            cur_texts.append(b_text)
            cur_len += len(b_text) + 2
            if cur_len >= TARGET_CHUNK_CHARS:
                flush()
            continue

        pieces = [(b_start, b_end, b_text)] if len(b_text) <= TARGET_CHUNK_CHARS else _split_long_prose(b_start, b_end, b_text)
        for p_start, p_end, p_text in pieces:
            if cur_texts and cur_len + len(p_text) + 2 > TARGET_CHUNK_CHARS:
                prev_tail = cur_texts[-1][-OVERLAP_CHARS:] if cur_texts else ""
                flush()
                if prev_tail and len(p_text) + len(prev_tail) < TARGET_CHUNK_CHARS:
                    cur_texts = [p_text]
                    cur_start = p_start
                    cur_end = p_end
                    cur_len = len(p_text)
                    continue
            if cur_start is None:
                cur_start = p_start
            cur_end = p_end
            cur_texts.append(p_text)
            cur_len += len(p_text) + 2

    flush()
    return packed


def parse_and_chunk_markdown(abs_path: Path, rel_path: str) -> ParsedDocument:
    raw_bytes = abs_path.read_bytes()
    file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    text = raw_bytes.decode("utf-8", errors="replace")
    fm, body, body_start_line = parse_frontmatter(text)

    default_tier, default_kind = _infer_defaults_from_path(rel_path)
    stem = abs_path.stem
    doc_id = str(fm.get("doc_id") or fm.get("id") or stem).strip()
    citation_key = str(fm.get("citation_key") or doc_id).strip()
    title = str(fm.get("title") or stem.replace("_", " ")).strip()
    doi = str(fm.get("doi") or "").strip()
    year_val = fm.get("year")
    try:
        year = int(year_val) if year_val not in (None, "") else None
    except (TypeError, ValueError):
        year = None
    evidence_tier = str(fm.get("evidence_tier") or default_tier).strip()
    kind = str(fm.get("kind") or fm.get("category") or default_kind).strip()
    status = str(fm.get("status") or "active").strip().lower()
    domain_tags = _as_str_list(fm.get("domain_tags"))
    key_entities = _as_str_list(fm.get("key_entities"))

    # Split body into sections by H1/H2/H3
    body_lines = body.splitlines()
    sections: list[tuple[str, str, list[tuple[int, str]]]] = []
    heading_stack: dict[int, str] = {}
    current_breadcrumb = title
    current_anchor = ""
    current_lines: list[tuple[int, str]] = []

    for offset, line in enumerate(body_lines):
        lineno = body_start_line + offset
        m = HEADING_RE.match(line)
        if m:
            if any(ln_txt.strip() for _, ln_txt in current_lines):
                sections.append((current_breadcrumb, current_anchor, current_lines))
            level = len(m.group(1))
            heading_text = m.group(2).strip()
            heading_anchor = (m.group(3) or "").strip()
            heading_stack[level] = heading_text
            for deeper in list(heading_stack.keys()):
                if deeper > level:
                    del heading_stack[deeper]
            current_breadcrumb = " > ".join(heading_stack[k] for k in sorted(heading_stack))
            current_anchor = heading_anchor
            current_lines = [(lineno, line)]
        else:
            current_lines.append((lineno, line))

    if any(ln_txt.strip() for _, ln_txt in current_lines):
        sections.append((current_breadcrumb, current_anchor, current_lines))

    entities_str = ", ".join(key_entities[:8]) if key_entities else ", ".join(domain_tags[:6])
    doi_part = f" | DOI: {doi}" if doi else ""
    ent_part = f" | Entities: {entities_str}" if entities_str else ""

    chunk_records: list[ChunkRecord] = []
    seen_hashes: set[str] = set()
    chunk_idx = 0

    for breadcrumb, sec_anchor, sec_lines in sections:
        blocks = _split_blocks(sec_lines)
        packed = _pack_section_blocks(blocks)
        for s_ln, e_ln, chunk_body in packed:
            body_lines_nonempty = [ln for ln in chunk_body.splitlines() if ln.strip()]
            if len(body_lines_nonempty) == 1 and body_lines_nonempty[0].lstrip().startswith("#"):
                continue
            anchor_id = _extract_anchor(chunk_body, sec_anchor)
            header_prefix = (
                f"[Doc: {citation_key}{doi_part} | Tier: {evidence_tier} | Kind: {kind} "
                f"| Section: {breadcrumb}{ent_part}]"
            )
            contextualized = f"{header_prefix}\n{chunk_body}"
            ch_hash = hashlib.sha256(f"{rel_path}:{s_ln}:{e_ln}:{contextualized}".encode("utf-8")).hexdigest()
            if ch_hash in seen_hashes:
                continue
            seen_hashes.add(ch_hash)
            chunk_records.append(
                ChunkRecord(
                    chunk_index=chunk_idx,
                    section_breadcrumb=breadcrumb,
                    anchor_id=anchor_id,
                    start_line=s_ln,
                    end_line=e_ln,
                    chunk_sha256=ch_hash,
                    contextualized_text=contextualized,
                    raw_text=chunk_body,
                )
            )
            chunk_idx += 1

    return ParsedDocument(
        doc_id=doc_id,
        file_path=rel_path.replace("\\", "/"),
        citation_key=citation_key,
        title=title,
        doi=doi,
        year=year,
        evidence_tier=evidence_tier,
        kind=kind,
        status=status,
        domain_tags=domain_tags,
        key_entities=key_entities,
        file_sha256=file_sha256,
        chunks=chunk_records,
    )
