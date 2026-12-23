"""Offline structure-routed PDF/Markdown ingestion into RAG-optimized reference/corpus Markdown."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]


def _slugify(text: str, max_len: int = 40) -> str:
    clean = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return clean[:max_len] or "Document"


def _add_section_anchors(md_text: str) -> str:
    out_lines: list[str] = []
    seen: dict[str, int] = {}
    for line in md_text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+?)\s*$", line)
        if m and "{#" not in line:
            hashes, heading = m.group(1), m.group(2).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")[:42] or "section"
            cnt = seen.get(slug, 0) + 1
            seen[slug] = cnt
            anchor = f"sec-{slug}" if cnt == 1 else f"sec-{slug}-{cnt}"
            out_lines.append(f"{hashes} {heading} {{#{anchor}}}")
        else:
            out_lines.append(line)
    return "\n".join(out_lines)


def _extract_pdf_pymupdf(pdf_path: Path) -> tuple[str, str]:
    import pymupdf  # type: ignore

    doc = pymupdf.open(str(pdf_path))
    pages_md: list[str] = []
    for idx, page in enumerate(doc, start=1):
        blocks = page.get_text("blocks", sort=True)
        page_lines = [f"## Page {idx} {{#sec-page-{idx}}}"]
        for b in blocks:
            txt = str(b[4]).strip()
            if txt:
                # Normalize soft hyphen line breaks inside paragraphs
                txt = re.sub(r"-\n([a-z])", r"\1", txt)
                page_lines.append(txt)
        # Preserve detected tables cleanly if available
        try:
            tabs = page.find_tables()
            for t_idx, tab in enumerate(tabs.tables if tabs else [], start=1):
                rows = tab.extract()
                if rows and len(rows) >= 2:
                    header = [str(c or "").replace("\n", " ").strip() for c in rows[0]]
                    md_rows = [
                        "| " + " | ".join(header) + " |",
                        "| " + " | ".join(["---"] * len(header)) + " |",
                    ]
                    for r in rows[1:]:
                        cells = [str(c or "").replace("\n", " ").strip() for c in r[: len(header)]]
                        while len(cells) < len(header):
                            cells.append("")
                        md_rows.append("| " + " | ".join(cells) + " |")
                    page_lines.append(f"\n### Page {idx} Table {t_idx} {{#sec-page-{idx}-table-{t_idx}}}\n" + "\n".join(md_rows))
        except Exception:
            pass
        pages_md.append("\n\n".join(page_lines))
    doc.close()
    return "\n\n".join(pages_md), "pymupdf-layout"


def _extract_pdf(pdf_path: Path, prefer_parser: str = "auto") -> tuple[str, str]:
    if prefer_parser in ("auto", "docling") and shutil.which("docling"):
        with tempfile.TemporaryDirectory() as tmpdir:
            res = subprocess.run(
                ["docling", str(pdf_path), "--to", "md", "--output", tmpdir],
                capture_output=True,
                text=True,
                check=False,
            )
            mds = list(Path(tmpdir).rglob("*.md"))
            if res.returncode == 0 and mds:
                return mds[0].read_text(encoding="utf-8", errors="replace"), "docling-tableformer"

    if prefer_parser in ("auto", "mineru") and shutil.which("magic-pdf"):
        with tempfile.TemporaryDirectory() as tmpdir:
            res = subprocess.run(
                ["magic-pdf", "-p", str(pdf_path), "-o", tmpdir, "-m", "auto"],
                capture_output=True,
                text=True,
                check=False,
            )
            mds = list(Path(tmpdir).rglob("*.md"))
            if res.returncode == 0 and mds:
                return mds[0].read_text(encoding="utf-8", errors="replace"), "mineru"

    return _extract_pdf_pymupdf(pdf_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest PDF or Markdown reference into RAG-ready corpus.")
    parser.add_argument("--input", required=True, help="Path to source PDF or Markdown file")
    parser.add_argument("--domain", default="chuck_honor", help="Subfolder under reference/corpus/")
    parser.add_argument("--citation-key", required=True, help="Unique citation key (e.g., Author2026Slug)")
    parser.add_argument("--title", required=True, help="Document title")
    parser.add_argument("--authors", default="", help="Semicolon-separated author list")
    parser.add_argument("--year", type=int, default=datetime.now(timezone.utc).year)
    parser.add_argument("--venue", default="", help="Journal, conference, or repository")
    parser.add_argument("--doi", default="", help="DOI string if available")
    parser.add_argument("--pmid", default="", help="PMID if available")
    parser.add_argument(
        "--tier",
        default="peer_reviewed",
        choices=["peer_reviewed", "preprint", "workbench_verified", "internal_empirical"],
    )
    parser.add_argument("--tags", default="", help="Comma-separated domain tags")
    parser.add_argument("--entities", default="", help="Comma-separated key scientific entities")
    parser.add_argument("--parser", default="auto", choices=["auto", "docling", "mineru", "pymupdf"])
    parser.add_argument("--reindex", action="store_true", help="Trigger local_rag_mcp incremental index after write")
    args = parser.parse_args()

    src = Path(args.input)
    if not src.is_absolute():
        src = (ROOT / src).resolve()
    if not src.exists():
        print(json.dumps({"error": f"Input file not found: {src}"}))
        return 1

    src_sha256 = hashlib.sha256(src.read_bytes()).hexdigest()
    if src.suffix.lower() == ".pdf":
        body_md, pipeline_name = _extract_pdf(src, prefer_parser=args.parser)
    else:
        body_md = src.read_text(encoding="utf-8", errors="replace")
        # Strip existing frontmatter if re-ingesting raw markdown
        if body_md.lstrip().startswith("---"):
            parts = body_md.split("---", 2)
            if len(parts) == 3:
                body_md = parts[2].lstrip()
        pipeline_name = "markdown-normalizer"

    body_md = _add_section_anchors(body_md)
    authors_list = [a.strip() for a in args.authors.split(";") if a.strip()] or ["Unknown"]
    first_author = _slugify(authors_list[0].split(",")[0].split()[-1], max_len=18)
    short_slug = _slugify(args.citation_key, max_len=32)
    doc_id = f"ref-{args.year}-{first_author.lower()}-{short_slug.lower()}"

    out_dir = ROOT / "reference" / "corpus" / _slugify(args.domain, max_len=24).lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{args.year}_{first_author}_{short_slug}.md"

    frontmatter = {
        "doc_id": doc_id,
        "citation_key": args.citation_key,
        "title": args.title,
        "authors": authors_list,
        "year": args.year,
        "venue": args.venue,
        "doi": args.doi,
        "pmid": args.pmid,
        "evidence_tier": args.tier,
        "kind": "reference",
        "status": "active",
        "domain_tags": [t.strip() for t in args.tags.split(",") if t.strip()],
        "key_entities": [e.strip() for e in args.entities.split(",") if e.strip()],
        "parser_pipeline": pipeline_name,
        "source_sha256": src_sha256,
        "ingested_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }

    fm_yaml = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()
    assembled = (
        f"---\n{fm_yaml}\n---\n"
        f"# {args.title}\n\n"
        f"## Atomic Claims Summary {{#sec-atomic-claims}}\n"
        f"- [anchor:{args.citation_key}:c01] TODO: Add verified primary quantitative claim with exact table/figure anchor.\n\n"
        f"{body_md.strip()}\n"
    )
    out_file.write_text(assembled, encoding="utf-8")

    reindex_result = None
    if args.reindex:
        proc = subprocess.run(
            [
                "uv",
                "run",
                "--project",
                str(ROOT / "tools" / "local_rag_mcp"),
                "python",
                str(ROOT / "tools" / "local_rag_mcp" / "cli.py"),
                "index",
            ],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                reindex_result = json.loads(proc.stdout)
            except Exception:
                reindex_result = {"raw": proc.stdout.strip()[:300]}

    print(
        json.dumps(
            {
                "status": "ok",
                "output_file": out_file.relative_to(ROOT).as_posix(),
                "doc_id": doc_id,
                "parser_pipeline": pipeline_name,
                "source_sha256": src_sha256,
                "bytes_written": len(assembled.encode("utf-8")),
                "reindex": reindex_result,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
