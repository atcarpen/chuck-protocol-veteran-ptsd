"""Comprehensive workspace budget, schema, hook, and RAG integrity validator."""

from __future__ import annotations

import json
import math
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

import yaml

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "hooks"))
from guard_and_lint import (  # noqa: E402
    INLINE_INCLUDE_RE,
    VALID_AGENT_KEYS,
    VALID_AGENT_MODELS,
    VALID_MAPPED_TOOLS,
    VALID_RULE_TRIGGERS,
)

RULES_TOKEN_BUDGET = 20_000
CUSTOMIZATIONS_TOKEN_BUDGET = 20_000
PER_FILE_BYTE_CAP = 24_000


def _est_tokens(text: str) -> int:
    return int(math.ceil(len(text.encode("utf-8")) / 4.0))


def _parse_fm(text: str) -> tuple[dict[str, Any] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing YAML frontmatter"
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        return None, "unterminated YAML frontmatter"
    try:
        parsed = yaml.safe_load("\n".join(lines[1:end_idx]))
    except Exception as exc:
        return None, f"YAML error: {exc}"
    if not isinstance(parsed, dict):
        return None, "frontmatter is not a mapping"
    return parsed, None


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    report: dict[str, Any] = {
        "rules_budget": {},
        "customizations_budget": {},
        "rules": [],
        "agents": [],
        "skills": [],
        "json_configs": {},
        "rag_vault": {},
    }

    # 1. Check AGENTS.md vs GEMINI.md
    agents_md = ROOT / "AGENTS.md"
    gemini_md = ROOT / "GEMINI.md"
    if gemini_md.exists():
        errors.append("Duplicate GEMINI.md found at workspace root alongside AGENTS.md.")
    if not agents_md.exists():
        errors.append("Missing root AGENTS.md.")
        agents_bytes = 0
        agents_tokens = 0
        agents_lines = 0
    else:
        agents_text = agents_md.read_text(encoding="utf-8")
        agents_bytes = len(agents_text.encode("utf-8"))
        agents_lines = len(agents_text.splitlines())
        agents_tokens = _est_tokens(agents_text)
        if agents_bytes > 4500:
            errors.append(f"AGENTS.md exceeds 4,500-byte target ({agents_bytes} bytes).")
        if agents_lines >= 115:
            errors.append(f"AGENTS.md exceeds 115-line cap ({agents_lines} lines).")
        if INLINE_INCLUDE_RE.search(agents_text):
            errors.append("AGENTS.md contains @[label](path) inline include.")

    total_rules_tokens = agents_tokens

    # 2. Check .agents/rules/*.md (flat scan)
    rules_dir = ROOT / ".agents" / "rules"
    if not rules_dir.exists():
        errors.append("Missing .agents/rules/ directory.")
    else:
        nested = [p.relative_to(ROOT).as_posix() for p in rules_dir.rglob("*.md") if p.parent != rules_dir]
        if nested:
            errors.append(f"Nested files under .agents/rules/ ignored by flat scan: {nested}")
        rule_files = sorted(rules_dir.glob("*.md"))
        if len(rule_files) < 4:
            warnings.append(f"Expected 4 rules in .agents/rules/, found {len(rule_files)}.")
        for rf in rule_files:
            txt = rf.read_text(encoding="utf-8")
            b_len = len(txt.encode("utf-8"))
            fm, err = _parse_fm(txt)
            if err or fm is None:
                errors.append(f"{rf.name}: {err}")
                continue
            trig = fm.get("trigger")
            desc = str(fm.get("description") or "").strip()
            if trig not in VALID_RULE_TRIGGERS:
                errors.append(f"{rf.name}: invalid trigger '{trig}'")
            if trig == "model_decision" and not desc:
                errors.append(f"{rf.name}: model_decision missing description")
            if trig == "glob" and not (fm.get("globs") or fm.get("glob")):
                errors.append(f"{rf.name}: glob trigger missing globs")
            if b_len >= 10000:
                errors.append(f"{rf.name}: exceeds 10,000-byte target ({b_len} bytes)")
            if INLINE_INCLUDE_RE.search(txt):
                errors.append(f"{rf.name}: contains @[label](path) inline include")

            if trig == "always_on":
                upfront_tok = _est_tokens(txt)
            elif trig == "model_decision":
                upfront_tok = _est_tokens(f"{rf.name}: {desc}") + 10
            else:
                upfront_tok = 0
            total_rules_tokens += upfront_tok
            report["rules"].append(
                {
                    "file": rf.name,
                    "trigger": trig,
                    "bytes": b_len,
                    "upfront_tokens": upfront_tok,
                }
            )

    # 3. Check .agents/agents/*.md
    total_custom_tokens = 0
    agents_dir = ROOT / ".agents" / "agents"
    if not agents_dir.exists():
        errors.append("Missing .agents/agents/ directory.")
    else:
        for af in sorted(agents_dir.glob("*.md")):
            txt = af.read_text(encoding="utf-8")
            b_len = len(txt.encode("utf-8"))
            fm, err = _parse_fm(txt)
            if err or fm is None:
                errors.append(f"agent {af.name}: {err}")
                continue
            unknown = sorted(set(fm.keys()) - VALID_AGENT_KEYS)
            if unknown:
                errors.append(f"agent {af.name}: unrecognized YAML keys {unknown}")
            name = str(fm.get("name") or "").strip()
            desc = str(fm.get("description") or "").strip()
            model = fm.get("model")
            tools = fm.get("tools") or []
            if not name or not desc:
                errors.append(f"agent {af.name}: missing name or description")
            if len(desc) > 260:
                errors.append(f"agent {af.name}: description > 260 chars ({len(desc)})")
            if model not in VALID_AGENT_MODELS:
                errors.append(f"agent {af.name}: invalid model '{model}'")
            bad_tools = [t for t in tools if t not in VALID_MAPPED_TOOLS]
            if bad_tools:
                errors.append(f"agent {af.name}: unmapped tools {bad_tools}")
            if b_len >= PER_FILE_BYTE_CAP:
                errors.append(f"agent {af.name}: exceeds 24,000 bytes ({b_len})")
            meta_tok = _est_tokens(f"{name} {af.name} {desc}") + 15
            total_custom_tokens += meta_tok
            report["agents"].append(
                {
                    "file": af.name,
                    "name": name,
                    "model": model,
                    "tools_count": len(tools),
                    "desc_chars": len(desc),
                    "bytes": b_len,
                    "meta_tokens": meta_tok,
                }
            )

    # 4. Check .agents/skills/*/SKILL.md
    skills_dir = ROOT / ".agents" / "skills"
    if not skills_dir.exists():
        errors.append("Missing .agents/skills/ directory.")
    else:
        for sf in sorted(skills_dir.glob("*/SKILL.md")):
            txt = sf.read_text(encoding="utf-8")
            b_len = len(txt.encode("utf-8"))
            l_cnt = len(txt.splitlines())
            fm, err = _parse_fm(txt)
            if err or fm is None:
                errors.append(f"skill {sf.parent.name}: {err}")
                continue
            name = str(fm.get("name") or "").strip()
            desc = str(fm.get("description") or "").strip()
            if not name or not desc:
                errors.append(f"skill {sf.parent.name}: missing name or description")
            if len(desc) > 260:
                errors.append(f"skill {sf.parent.name}: description > 260 chars ({len(desc)})")
            if l_cnt >= 350 or b_len >= PER_FILE_BYTE_CAP:
                errors.append(f"skill {sf.parent.name}: exceeds size cap ({l_cnt} lines, {b_len} bytes)")
            meta_tok = _est_tokens(f"{name} {sf.parent.name} {desc}") + 15
            total_custom_tokens += meta_tok
            report["skills"].append(
                {
                    "skill": sf.parent.name,
                    "name": name,
                    "lines": l_cnt,
                    "bytes": b_len,
                    "desc_chars": len(desc),
                    "meta_tokens": meta_tok,
                }
            )

    # 5. Validate JSON config & schema files
    json_targets = [
        ".agents/mcp_config.json",
        ".agents/hooks.json",
        ".agents/environment.json",
        "reference/schemas/workbench_run_schema.json",
        "reference/schemas/curated_dataset_schema.json",
    ]
    for rel in json_targets:
        p = ROOT / rel
        if not p.exists():
            if rel.startswith(".agents/"):
                errors.append(f"Missing required JSON config: {rel}")
            else:
                warnings.append(f"Schema not yet present: {rel}")
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            report["json_configs"][rel] = "valid"
            if rel == ".agents/mcp_config.json":
                servers = data.get("mcpServers") or {}
                total_custom_tokens += len(servers) * 120  # lazy stub estimate
        except Exception as exc:
            errors.append(f"Invalid JSON in {rel}: {exc}")

    # 6. Check RAG SQLite DB health (if indexed)
    db_path = ROOT / "local" / "rag_index" / "science_vault.db"
    if db_path.exists():
        try:
            with sqlite3.connect(str(db_path)) as conn:
                docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
                chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            report["rag_vault"] = {
                "exists": True,
                "documents": int(docs),
                "chunks": int(chunks),
                "size_kb": round(db_path.stat().st_size / 1024.0, 1),
            }
        except Exception as exc:
            errors.append(f"RAG SQLite DB error: {exc}")
    else:
        report["rag_vault"] = {"exists": False}

    rules_pct = round(100.0 * total_rules_tokens / RULES_TOKEN_BUDGET, 2)
    custom_pct = round(100.0 * total_custom_tokens / CUSTOMIZATIONS_TOKEN_BUDGET, 2)
    report["rules_budget"] = {
        "agents_md_bytes": agents_bytes,
        "agents_md_lines": agents_lines,
        "estimated_tokens": total_rules_tokens,
        "budget_limit": RULES_TOKEN_BUDGET,
        "percent_used": rules_pct,
    }
    report["customizations_budget"] = {
        "estimated_tokens": total_custom_tokens,
        "budget_limit": CUSTOMIZATIONS_TOKEN_BUDGET,
        "percent_used": custom_pct,
    }
    if rules_pct >= 15.0:
        errors.append(f"Aggregate Rules budget {rules_pct}% exceeds 15% target.")
    if custom_pct >= 10.0:
        errors.append(f"Aggregate Customizations metadata budget {custom_pct}% exceeds 10% target.")

    report["errors"] = errors
    report["warnings"] = warnings
    report["status"] = "PASS" if not errors else "FAIL"
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
