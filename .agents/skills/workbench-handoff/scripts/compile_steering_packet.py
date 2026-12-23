"""Compile bounded, OPSEC-checked outbound RLEF steering packets for Co-Scientist Workbench."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]

MAX_WORDS = 1800
MAX_STAGED_FILES = 20
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024

CONFIDENTIAL_PATTERNS = [
    (re.compile(r"\bSPEAR\b"), "NDA term 'SPEAR' detected"),
    (re.compile(r"\bProject\s+Rainier\b", re.IGNORECASE), "NDA term 'Project Rainier' detected"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "Potential SSN pattern detected"),
    (re.compile(r"\b(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,})\b"), "Potential API key secret detected"),
]


def _load_negative_constraints() -> list[str]:
    items: list[str] = []
    nr_dir = ROOT / "memory" / "negative_results"
    if nr_dir.exists():
        for p in sorted(nr_dir.glob("*.md")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            fm = {}
            body = txt
            if txt.startswith("---"):
                parts = txt.split("---", 2)
                if len(parts) == 3:
                    fm = yaml.safe_load(parts[1]) or {}
                    body = parts[2].strip()
            if str(fm.get("status", "active")).lower() != "active":
                continue
            nid = fm.get("doc_id") or fm.get("id") or p.stem
            title = fm.get("title") or p.stem
            summary = ""
            for ln in body.splitlines():
                stripped = ln.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                if "exclusion rule" in stripped.lower() or "countermeasure" in stripped.lower() or "directive" in stripped.lower():
                    cleaned = re.sub(r"^[-*]\s+", "", stripped).strip()
                    cleaned = re.sub(r"^\*\*(?:Exclusion Rule|Countermeasure|Directive):\*\*\s*", "", cleaned, flags=re.IGNORECASE)
                    summary = cleaned
                    break
            items.append(f"- **[{nid}] {title}:** {summary or 'Do not re-propose or conflate in Workbench hypotheses.'}")
    return items


def _load_adr_summary(adr_rel: str) -> str:
    p = (ROOT / adr_rel).resolve()
    if not p.exists():
        return "No ADR file provided; freeze scoring metrics before launching Computational Discovery."
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    # Strip YAML frontmatter
    if lines and lines[0].strip() == "---":
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), 0)
        lines = lines[end + 1 :]
    # Keep compact excerpt (<= 30 non-empty lines)
    kept = [ln for ln in lines if ln.strip()][:28]
    return "\n".join(kept)


def _extract_seed_prompt_and_deltas(goal_path: Path) -> tuple[str, str]:
    txt = goal_path.read_text(encoding="utf-8", errors="replace")
    # If this is Google_Co_Scientist_Seed_Packet.md, pull Section 1 text block cleanly
    m = re.search(r"```text\s*(.*?)```", txt, re.DOTALL)
    if m:
        core = m.group(1).strip()
        # Split goal/tasks from empirical priors if present
        priors_m = re.search(r"(BACKGROUND & EMPIRICAL PRIORS.*?)(?=CO-SCIENTIST TASKS|$)", core, re.DOTALL)
        tasks_m = re.search(r"(CO-SCIENTIST TASKS.*)", core, re.DOTALL)
        goal_m = re.search(r"(RESEARCH GOAL:.*?)(?=BACKGROUND & EMPIRICAL PRIORS|$)", core, re.DOTALL)
        goal_part = ((goal_m.group(1).strip() if goal_m else "") + "\n\n" + (tasks_m.group(1).strip() if tasks_m else "")).strip()
        deltas_part = priors_m.group(1).strip() if priors_m else core
        return goal_part, deltas_part
    return txt[:2500].strip(), "See staged baseline CSV summaries and local results_summary.json."


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile sanitized outbound Co-Scientist Workbench steering packet.")
    parser.add_argument("--steer-id", required=True, help="Short steering packet ID (e.g., 001_chuck-protocol)")
    parser.add_argument("--goal-file", default="Google_Co_Scientist_Seed_Packet.md", help="Source goal/seed Markdown path")
    parser.add_argument("--deltas-file", default="", help="Optional empirical outcome deltas Markdown path")
    parser.add_argument("--adr", default="memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md")
    parser.add_argument("--compute-tier", default="deep-tournament", choices=["light-scan", "deep-tournament", "computational-discovery"])
    parser.add_argument("--stage-files", default="", help="Comma-separated workspace-relative CSV/MD files to stage for upload")
    parser.add_argument("--date", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    args = parser.parse_args()

    goal_path = (ROOT / args.goal_file).resolve()
    if not goal_path.exists():
        print(json.dumps({"error": f"Goal file not found: {goal_path}"}))
        return 1

    goal_block, default_deltas = _extract_seed_prompt_and_deltas(goal_path)
    if args.deltas_file:
        dp = (ROOT / args.deltas_file).resolve()
        deltas_block = dp.read_text(encoding="utf-8", errors="replace").strip() if dp.exists() else default_deltas
    else:
        deltas_block = default_deltas

    negatives = _load_negative_constraints()
    neg_block = "\n".join(negatives) if negatives else "- None logged yet."
    adr_block = _load_adr_summary(args.adr)

    # Validate staged upload manifest
    staged_list = [s.strip() for s in args.stage_files.split(",") if s.strip()]
    if len(staged_list) > MAX_STAGED_FILES:
        print(json.dumps({"error": f"Staged file count {len(staged_list)} exceeds Antigravity limit of {MAX_STAGED_FILES}."}))
        return 1

    staged_meta: list[str] = []
    total_bytes = 0
    for rel in staged_list:
        fp = (ROOT / rel).resolve()
        if not fp.exists():
            print(json.dumps({"error": f"Staged file missing: {rel}"}))
            return 1
        sz = fp.stat().st_size
        if sz > MAX_FILE_BYTES:
            print(json.dumps({"error": f"Staged file {rel} exceeds 50 MiB limit ({sz} bytes)."}))
            return 1
        total_bytes += sz
        staged_meta.append(f"- `{rel}` ({round(sz / 1024.0, 1)} KiB)")
    if total_bytes > MAX_TOTAL_BYTES:
        print(json.dumps({"error": f"Total staged size {total_bytes} bytes exceeds 100 MiB upload ceiling."}))
        return 1

    staged_section = "\n".join(staged_meta) if staged_meta else "- None staged (text-only brief)."

    packet = f"""---
packet_id: "{args.date}_steer-{args.steer_id}"
created_date: "{args.date}"
target_surface: "https://labs.google.com/science/workbench/projects"
compute_tier: "{args.compute_tier}"
adr_contract: "{args.adr}"
staged_file_count: {len(staged_list)}
confidentiality_audit: "passed"
---
# Outbound Co-Scientist Workbench Steering Packet: {args.steer_id}

> **Operator Note:** Confirm human approval before submitting to `https://labs.google.com/science/workbench/projects` (`compute_tier: {args.compute_tier}`). Note that Co-Scientist's `Hypothesis Generation` runner attaches `.md` briefings directly (not raw `.csv`/`.json`). Extract the top **3–5 distinct mechanism-class hypotheses** from `cosci/run-<N>/high-potential/` + `ranking.html` plus `Provenance Beta` / `knowledge.md` attributions into `workbench_exports/runs/`.

## 1. Calibrated Goal & Steerable Compute Directive
- **Requested Workbench Mode:** `{args.compute_tier}` (Generate -> Reflection Critique -> Pairwise Elo Debate -> Proximity Clustering -> Evolution).
- **Mandatory Mechanistic Coverage:** Evaluate competing hypotheses across Visuospatial–Motor Reconsolidation Interference (`H1`, Criterion B), Effort-Driven Reward Restoration (`H2`, Criterion D), Deterministic Causal Control vs. Commercial Shop Confounding (`H3`, Criterion E dissociation), and Shoulder-to-Shoulder Engagement Bridge (`H4`, Criterion C / 36.5% talk-therapy dropout).

{goal_block}

## 2. Empirical Outcome Deltas & Baseline Priors
{deltas_block}

## 3. Hard Negative Constraints (`DO NOT RE-EXPLORE`)
{neg_block}

## 4. Frozen Optimization & Evaluation Contract (`{args.adr}`)
{adr_block}

## 5. Staged Supporting Uploads (`<= 20` files, `<= 100 MiB` total)
{staged_section}
"""

    # Confidentiality & OPSEC gate (fail-closed)
    for pat, msg in CONFIDENTIAL_PATTERNS:
        if pat.search(packet):
            print(json.dumps({"error": f"Confidentiality check FAILED: {msg}. Scrub before staging."}))
            return 1

    word_count = len(packet.split())
    if word_count > MAX_WORDS:
        print(json.dumps({"error": f"Steering packet word count ({word_count}) exceeds {MAX_WORDS}-word ceiling. Tighten deltas/ADR excerpt."}))
        return 1

    out_dir = ROOT / "workbench_exports" / "outbound"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{args.date}_steer-{args.steer_id}.md"
    out_file.write_text(packet, encoding="utf-8")

    print(
        json.dumps(
            {
                "status": "ok",
                "output_file": out_file.relative_to(ROOT).as_posix(),
                "word_count": word_count,
                "max_words": MAX_WORDS,
                "staged_files": len(staged_list),
                "total_staged_kib": round(total_bytes / 1024.0, 1),
                "negative_constraints_injected": len(negatives),
                "confidentiality_audit": "passed",
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
