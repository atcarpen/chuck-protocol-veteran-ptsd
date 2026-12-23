"""Compounding memory curator: atomic LL/NR writers, D < N*C graduation audit, and archival."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "entry"


def _parse_card(path: Path) -> tuple[dict[str, Any], str]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    if txt.startswith("---"):
        parts = txt.split("---", 2)
        if len(parts) == 3:
            fm = yaml.safe_load(parts[1]) or {}
            return (fm if isinstance(fm, dict) else {}), parts[2].strip()
    return {}, txt


def _next_seq(folder: Path, prefix: str, date_compact: str) -> int:
    pat = re.compile(rf"^{re.escape(prefix)}-{date_compact}-(\d{{3}})_")
    mx = 0
    if folder.exists():
        for f in folder.glob("*.md"):
            m = pat.match(f.name)
            if m:
                mx = max(mx, int(m.group(1)))
    return mx + 1


def cmd_status() -> int:
    ll_dir = ROOT / "memory" / "lessons_learned"
    nr_dir = ROOT / "memory" / "negative_results"
    adr_dir = ROOT / "memory" / "decisions"
    arch_dorm = ROOT / "memory" / "archive" / "dormant_scars"
    arch_grad = ROOT / "memory" / "archive" / "graduated_scars"
    ledger = ROOT / "memory" / "ACTIVE_LEDGER.md"

    out = {
        "active_ledger_bytes": ledger.stat().st_size if ledger.exists() else 0,
        "active_ledger_lines": len(ledger.read_text(encoding="utf-8").splitlines()) if ledger.exists() else 0,
        "lessons_learned_count": len(list(ll_dir.glob("*.md"))) if ll_dir.exists() else 0,
        "negative_results_count": len(list(nr_dir.glob("*.md"))) if nr_dir.exists() else 0,
        "decisions_adr_count": len(list(adr_dir.glob("*.md"))) if adr_dir.exists() else 0,
        "archived_dormant_count": len(list(arch_dorm.glob("*.md"))) if arch_dorm.exists() else 0,
        "archived_graduated_count": len(list(arch_grad.glob("*.md"))) if arch_grad.exists() else 0,
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_add_lesson(args: argparse.Namespace) -> int:
    now = datetime.now(timezone.utc)
    d_compact = now.strftime("%Y%m%d")
    d_iso = now.strftime("%Y-%m-%d")
    ll_dir = ROOT / "memory" / "lessons_learned"
    ll_dir.mkdir(parents=True, exist_ok=True)
    seq = _next_seq(ll_dir, "LL", d_compact)
    doc_id = f"LL-{d_compact}-{seq:03d}"
    fname = f"{doc_id}_{_slug(args.title)}.md"
    target = ll_dir / fname

    fm = {
        "doc_id": doc_id,
        "citation_key": doc_id,
        "title": args.title,
        "date": d_iso,
        "category": args.category,
        "phase": args.phase,
        "evidence_tier": "internal_empirical",
        "kind": "lesson_learned",
        "status": "active",
        "exposure_count": args.exposure_count,
        "recurrence_count": args.exposure_count,
        "graduated_to": "",
        "superseded_by": "",
        "domain_tags": [t.strip() for t in args.tags.split(",") if t.strip()],
    }
    content = (
        f"---\n{yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()}\n---\n"
        f"# Lesson: {args.title}\n\n"
        f"## Causal Invariant {{#sec-invariant}}\n"
        f"`[{doc_id}]` ∵ {args.trigger} → ∴ {args.constraint}\n\n"
        f"## Empirical Verification {{#sec-verification}}\n"
        f"{args.verification}\n\n"
        f"## Graduation Threshold ($D < N \\cdot C$) {{#sec-graduation}}\n"
        f"- Promote via `/learn` on `exposure_count >= 2` into `.agents/hooks.json` (deterministic), `.agents/skills/` (procedural), or `.agents/rules/` (behavioral with rationale+outcome comment).\n"
    )
    target.write_text(content, encoding="utf-8")
    print(json.dumps({"status": "ok", "doc_id": doc_id, "file": target.relative_to(ROOT).as_posix()}, indent=2))
    return 0


def cmd_add_negative(args: argparse.Namespace) -> int:
    now = datetime.now(timezone.utc)
    d_compact = now.strftime("%Y%m%d")
    d_iso = now.strftime("%Y-%m-%d")
    nr_dir = ROOT / "memory" / "negative_results"
    nr_dir.mkdir(parents=True, exist_ok=True)
    seq = _next_seq(nr_dir, "NR", d_compact)
    doc_id = f"NR-{d_compact}-{seq:03d}"
    fname = f"{doc_id}_{_slug(args.title)}.md"
    target = nr_dir / fname

    fm = {
        "doc_id": doc_id,
        "citation_key": doc_id,
        "title": args.title,
        "date": d_iso,
        "category": args.category,
        "evidence_tier": "internal_empirical",
        "kind": "negative_result",
        "status": "active",
        "domain_tags": [t.strip() for t in args.tags.split(",") if t.strip()],
    }
    content = (
        f"---\n{yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()}\n---\n"
        f"# Negative Result: {args.title}\n\n"
        f"## Refutation Evidence {{#sec-evidence}}\n"
        f"{args.evidence}\n\n"
        f"## Outbound Exclusion Rule (DO NOT RE-EXPLORE) {{#sec-exclusion}}\n"
        f"- **Exclusion Rule:** {args.directive}\n"
    )
    target.write_text(content, encoding="utf-8")

    # Append summary row to master memory/negative_results.md
    master = ROOT / "memory" / "negative_results.md"
    if master.exists():
        row = f"| `{doc_id}` | {d_iso} | `{args.category}` | {args.title} | {args.directive} |\n"
        with master.open("a", encoding="utf-8") as fh:
            fh.write(row)

    print(json.dumps({"status": "ok", "doc_id": doc_id, "file": target.relative_to(ROOT).as_posix()}, indent=2))
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    ll_dir = ROOT / "memory" / "lessons_learned"
    if args.archive_id:
        matches = list(ll_dir.glob(f"{args.archive_id}*.md")) if ll_dir.exists() else []
        if not matches:
            print(json.dumps({"error": f"No active lesson matching '{args.archive_id}'"}))
            return 1
        src = matches[0]
        fm, body = _parse_card(src)
        fm["status"] = args.target
        if args.graduated_to:
            fm["graduated_to"] = args.graduated_to
        dest_dir = ROOT / "memory" / "archive" / (f"{args.target}_scars")
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        dest.write_text(f"---\n{yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()}\n---\n{body}\n", encoding="utf-8")
        src.unlink()
        print(json.dumps({"status": "ok", "archived_to": dest.relative_to(ROOT).as_posix(), "new_status": args.target}, indent=2))
        return 0

    candidates = []
    active_lessons = []
    if ll_dir.exists():
        for p in sorted(ll_dir.glob("*.md")):
            fm, _ = _parse_card(p)
            exp = int(fm.get("exposure_count") or fm.get("recurrence_count") or 1)
            entry = {
                "doc_id": fm.get("doc_id") or p.stem,
                "title": fm.get("title") or p.stem,
                "category": fm.get("category") or "",
                "exposure_count": exp,
                "file": p.relative_to(ROOT).as_posix(),
            }
            active_lessons.append(entry)
            if exp >= 2:
                rec = "hook (.agents/hooks.json)" if entry["category"] in ("code_bug", "rag_pipeline", "tool_quirk") else "rule/skill via /learn"
                candidates.append({**entry, "recommended_target": rec})

    journal_dir = ROOT / "local" / "memory" / "journal"
    journal_entries = 0
    if journal_dir.exists():
        for jf in journal_dir.glob("*.jsonl"):
            journal_entries += sum(1 for ln in jf.read_text(encoding="utf-8").splitlines() if ln.strip())

    print(
        json.dumps(
            {
                "status": "ok",
                "active_lessons_count": len(active_lessons),
                "promotion_candidates_exposure_ge_2": candidates,
                "tier0_journal_records": journal_entries,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Compounding memory curator and anti-rot auditor.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Inspect memory counts and ACTIVE_LEDGER byte budget")

    p_ll = sub.add_parser("add-lesson", help="Add atomic LL-YYYYMMDD-NNN lesson card")
    p_ll.add_argument("--title", required=True)
    p_ll.add_argument("--category", default="workflow_breakthrough")
    p_ll.add_argument("--phase", default="empirical_modeling")
    p_ll.add_argument("--trigger", required=True)
    p_ll.add_argument("--constraint", required=True)
    p_ll.add_argument("--verification", required=True)
    p_ll.add_argument("--exposure-count", type=int, default=1)
    p_ll.add_argument("--tags", default="research-ops")

    p_nr = sub.add_parser("add-negative", help="Add atomic NR-YYYYMMDD-NNN negative result card")
    p_nr.add_argument("--title", required=True)
    p_nr.add_argument("--category", default="falsified_hypothesis")
    p_nr.add_argument("--evidence", required=True)
    p_nr.add_argument("--directive", required=True)
    p_nr.add_argument("--tags", default="negative-result")

    p_aud = sub.add_parser("audit", help="Audit D < N*C graduation candidates or archive a card")
    p_aud.add_argument("--archive-id", default="", help="Doc ID prefix to archive")
    p_aud.add_argument("--target", default="graduated", choices=["graduated", "dormant"])
    p_aud.add_argument("--graduated-to", default="", help="Hook/rule/skill path that absorbed the lesson")

    args = parser.parse_args()
    if args.cmd == "status":
        return cmd_status()
    if args.cmd == "add-lesson":
        return cmd_add_lesson(args)
    if args.cmd == "add-negative":
        return cmd_add_negative(args)
    if args.cmd == "audit":
        return cmd_audit(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
