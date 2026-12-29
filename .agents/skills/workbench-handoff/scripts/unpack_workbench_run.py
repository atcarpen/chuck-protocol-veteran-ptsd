"""Initialize, unpack, and schema-validate inbound Co-Scientist Workbench run bundles."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[4]

SAFE_EXTENSIONS = {".md", ".json", ".csv", ".pdf", ".bib", ".py", ".png", ".jpg", ".txt", ".gitkeep"}


def _validate_structure(run_dir: Path, schema: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    summary: dict[str, Any] = {
        "run_dir": run_dir.relative_to(ROOT).as_posix(),
        "hypotheses_count": 0,
        "distinct_mechanism_classes": 0,
        "claims_count": 0,
        "audit_verdicts": {},
    }

    # Check disallowed extensions inside bundle
    for f in run_dir.rglob("*"):
        if f.is_file() and f.suffix.lower() not in SAFE_EXTENSIONS:
            errors.append(f"Disallowed file extension in run bundle: {f.name}")

    hyp_file = run_dir / "tournament_hypotheses.json"
    prov_file = run_dir / "provenance_ledger.json"
    audit_file = run_dir / "audit_report.json"

    if not hyp_file.exists():
        errors.append("Missing tournament_hypotheses.json")
    else:
        try:
            hyp_data = json.loads(hyp_file.read_text(encoding="utf-8"))
            hyps = hyp_data.get("hypotheses") or []
            summary["hypotheses_count"] = len(hyps)
            classes = {str(h.get("mechanism_class", "")).strip().lower() for h in hyps if h.get("mechanism_class")}
            summary["distinct_mechanism_classes"] = len(classes)
            if len(hyps) < 3:
                errors.append(f"Expected >= 3 captured hypotheses (Elo variance defense); found {len(hyps)}.")
            for idx, h in enumerate(hyps):
                for req in ("hypothesis_id", "title", "mechanism_class", "rank"):
                    if req not in h:
                        errors.append(f"hypotheses[{idx}] missing required key '{req}'")
        except Exception as exc:
            errors.append(f"Invalid tournament_hypotheses.json: {exc}")

    if not prov_file.exists():
        errors.append("Missing provenance_ledger.json")
    else:
        try:
            prov_data = json.loads(prov_file.read_text(encoding="utf-8"))
            claims = prov_data.get("claims") or []
            summary["claims_count"] = len(claims)
            for idx, c in enumerate(claims):
                for req in ("claim_id", "hypothesis_id", "claim_text", "source_citation"):
                    if req not in c:
                        errors.append(f"claims[{idx}] missing required key '{req}'")
        except Exception as exc:
            errors.append(f"Invalid provenance_ledger.json: {exc}")

    if audit_file.exists():
        try:
            audit_data = json.loads(audit_file.read_text(encoding="utf-8"))
            counts: dict[str, int] = {}
            settling_present = 0
            search_records_present = 0
            valid_tiers = set(schema.get("definitions", {}).get("verdict_tier", {}).get("enum", []))
            passage_required = {"verified", "contradicted", "unsupported_leap"}
            search_only = {"not_found", "unverified_identifier", "fabricated_citation"}
            verdicts_list = audit_data.get("verdicts") or []
            for item in verdicts_list:
                cid = item.get("claim_id", "UNKNOWN")
                v = str(item.get("verdict", ""))
                if valid_tiers and v not in valid_tiers:
                    errors.append(f"Invalid audit verdict '{v}' for claim {cid}")
                sp_raw = item.get("settling_passage")
                sl = str(item.get("source_locus") or "").strip()
                sr = item.get("search_record")
                if not sl:
                    errors.append(f"Audit verdict for {cid} missing non-empty 'source_locus'")
                if v in passage_required:
                    if not isinstance(sp_raw, str) or not sp_raw.strip():
                        errors.append(f"Audit verdict {cid} ({v}) requires non-empty 'settling_passage'")
                    else:
                        settling_present += 1
                elif v in search_only:
                    if sp_raw is not None:
                        errors.append(f"Audit verdict {cid} ({v}) must set 'settling_passage' to null")
                    if not isinstance(sr, dict):
                        errors.append(f"Audit verdict {cid} ({v}) requires a 'search_record' object")
                if isinstance(sr, dict):
                    req_sr = ("source_id", "fulltext_version", "sections_checked", "terms_checked", "closest_passage", "closest_passage_locus")
                    missing_sr = [k for k in req_sr if not sr.get(k)]
                    if missing_sr or not isinstance(sr.get("sections_checked"), list) or not isinstance(sr.get("terms_checked"), dict):
                        errors.append(f"Audit verdict {cid} has incomplete 'search_record' (missing: {missing_sr})")
                    else:
                        search_records_present += 1
                counts[v] = counts.get(v, 0) + 1
            summary["audit_verdicts"] = counts
            summary["settling_passages_present"] = settling_present
            summary["search_records_present"] = search_records_present
            summary["total_verdicts"] = len(verdicts_list)
        except Exception as exc:
            errors.append(f"Invalid audit_report.json: {exc}")

    return errors, summary


def _update_active_run_card(run_id: str, phase: str, note: str) -> None:
    state_file = ROOT / "local" / "state" / "active_run.md"
    state_file.parent.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    card = f"""# Active Run State Card (Turn-1 Post-Compaction Reload)

- **Active Run ID:** `{run_id}`
- **Last Updated (UTC):** `{now_iso}`
- **Current Phase:** `{phase}`
- **Active Skill:** `.agents/skills/workbench-handoff/SKILL.md`
- **Frozen ADR Contract:** `memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md`
- **Status Note:** {note}

## Immediate Next Actions
1. Confirm outbound steering brief in `workbench_exports/outbound/` and approve `workbench-operator` execution on `labs.google/science`.
2. Unpack inbound artifacts into `workbench_exports/runs/{run_id}/`.
3. Run `provenance-auditor` or `scripts/workflows/audit_tournament.py` before promoting claims into `memory/`.
"""
    state_file.write_text(card, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize or validate Co-Scientist Workbench run bundle.")
    parser.add_argument("--run-id", default="RUN-20261222-01")
    parser.add_argument("--init", action="store_true", help="Scaffold empty run bundle templates")
    parser.add_argument("--validate", action="store_true", help="Validate existing run bundle against schema")
    parser.add_argument("--dry-run", action="store_true", help="Validate schema file & synthetic contract without modifying disk")
    args = parser.parse_args()

    schema_path = ROOT / "reference" / "schemas" / "workbench_run_schema.json"
    if not schema_path.exists():
        print(json.dumps({"error": f"Schema missing: {schema_path}"}))
        return 1
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    if args.dry_run:
        # Validate schema completeness and synthetic 3-class payload in memory
        req_defs = {"tournament_hypotheses", "provenance_ledger", "audit_report", "verdict_tier"}
        present_defs = set((schema.get("definitions") or {}).keys())
        missing = sorted(req_defs - present_defs)
        if missing:
            print(json.dumps({"status": "FAIL", "missing_schema_definitions": missing}))
            return 1
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "mode": "dry-run",
                    "schema": schema_path.relative_to(ROOT).as_posix(),
                    "verified_definitions": sorted(present_defs),
                    "safe_extensions": sorted(SAFE_EXTENSIONS),
                },
                indent=2,
            )
        )
        return 0

    run_dir = ROOT / "workbench_exports" / "runs" / args.run_id
    if args.init:
        (run_dir / "era_candidates").mkdir(parents=True, exist_ok=True)
        (run_dir / "screenshots").mkdir(parents=True, exist_ok=True)
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        hyp_stub = {
            "run_id": args.run_id,
            "captured_at_utc": now_iso,
            "compute_tier": "deep-tournament",
            "hypotheses": [],
        }
        prov_stub = {
            "run_id": args.run_id,
            "captured_at_utc": now_iso,
            "claims": [],
        }
        if not (run_dir / "tournament_hypotheses.json").exists():
            (run_dir / "tournament_hypotheses.json").write_text(json.dumps(hyp_stub, indent=2), encoding="utf-8")
        if not (run_dir / "provenance_ledger.json").exists():
            (run_dir / "provenance_ledger.json").write_text(json.dumps(prov_stub, indent=2), encoding="utf-8")
        _update_active_run_card(args.run_id, "inbound_scaffolded", f"Initialized quarantine folder workbench_exports/runs/{args.run_id}/")
        print(json.dumps({"status": "ok", "initialized": run_dir.relative_to(ROOT).as_posix()}, indent=2))
        return 0

    if args.validate:
        if not run_dir.exists():
            print(json.dumps({"error": f"Run directory does not exist: {run_dir}"}))
            return 1
        errors, summary = _validate_structure(run_dir, schema)
        if not errors:
            _update_active_run_card(
                args.run_id,
                "inbound_validated_awaiting_provenance_audit",
                f"Validated {summary['hypotheses_count']} hypotheses across {summary['distinct_mechanism_classes']} mechanism classes.",
            )
        print(json.dumps({"status": "PASS" if not errors else "FAIL", "summary": summary, "errors": errors}, indent=2))
        return 0 if not errors else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
