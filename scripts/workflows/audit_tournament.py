"""Dynamic Antigravity Workflow (/run-workflow): Parallel Provenance Audit of Top Workbench Hypotheses.

Usage via run_workflow tool:
  run_workflow(
      ScriptPath="<workspace>/scripts/workflows/audit_tournament.py",
      Args={"run_id": "RUN-20261222-01"},
      Description="Parallel provenance audit of Co-Scientist Workbench tournament hypotheses",
  )
"""

import json
from datetime import datetime, timezone
from pathlib import Path

workspace = Path(WORKSPACES[0]).resolve()
run_id = args.get("run_id", "RUN-20261222-01")
run_dir = workspace / "workbench_exports" / "runs" / run_id
hyp_path = run_dir / "tournament_hypotheses.json"
prov_path = run_dir / "provenance_ledger.json"
audit_out_path = run_dir / "audit_report.json"

phase("Load Workbench Quarantine Bundle")
if not hyp_path.exists() or not prov_path.exists():
    raise FileNotFoundError(
        f"Missing required quarantine files in {run_dir}. Expected tournament_hypotheses.json and provenance_ledger.json."
    )

hyp_data = json.loads(hyp_path.read_text(encoding="utf-8"))
prov_data = json.loads(prov_path.read_text(encoding="utf-8"))
hypotheses = (hyp_data.get("hypotheses") or [])[:5]
all_claims = prov_data.get("claims") or []

log(f"Loaded {len(hypotheses)} top hypotheses and {len(all_claims)} inline claims for {run_id}")

AUDIT_SCHEMA = {
    "type": "object",
    "required": ["hypothesis_id", "mechanism_class", "overall_status", "claim_verdicts", "co_citation_flag", "summary"],
    "properties": {
        "hypothesis_id": {"type": "string"},
        "mechanism_class": {"type": "string"},
        "overall_status": {"type": "string", "enum": ["ready_for_experiment", "needs_revision", "quarantined"]},
        "co_citation_flag": {"type": "boolean"},
        "summary": {"type": "string"},
        "claim_verdicts": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "claim_id",
                    "verdict",
                    "rationale",
                    "settling_passage",
                    "source_locus",
                    "search_record",
                    "independent_primary_sources",
                ],
                "properties": {
                    "claim_id": {"type": "string"},
                    "verdict": {
                        "type": "string",
                        "enum": [
                            "verified",
                            "contradicted",
                            "not_found",
                            "unsupported_leap",
                            "unverified_identifier",
                            "fabricated_citation",
                        ],
                    },
                    "rationale": {"type": "string"},
                    "settling_passage": {"type": ["string", "null"]},
                    "source_locus": {"type": "string"},
                    "search_record": {
                        "type": ["object", "null"],
                        "properties": {
                            "source_id": {"type": "string"},
                            "fulltext_version": {"type": "string"},
                            "sections_checked": {"type": "array", "items": {"type": "string"}},
                            "terms_checked": {"type": "object"},
                            "closest_passage": {"type": "string"},
                            "closest_passage_locus": {"type": "string"},
                        },
                    },
                    "independent_primary_sources": {"type": "integer"},
                },
            },
        },
    },
}


def _build_audit_prompt(hyp: dict) -> str:
    hid = hyp.get("hypothesis_id", "UNKNOWN")
    claims_for_h = [c for c in all_claims if c.get("hypothesis_id") == hid]
    return f"""Audit Workbench Hypothesis {hid} ({hyp.get('title', '')}) strictly as an independent provenance auditor.

HYPOTHESIS RECORD:
{json.dumps(hyp, indent=2, ensure_ascii=False)}

LINKED INLINE CLAIMS TO VERIFY:
{json.dumps(claims_for_h, indent=2, ensure_ascii=False)}

INSTRUCTIONS:
1. Query local Hybrid RAG (`uv run --project tools/local_rag_mcp python tools/local_rag_mcp/cli.py search "<query>"` and `negatives "<query>"`) and DuckDB SQL (`sql "<SELECT ...>"`) to check for contradictions with local federal/VA datasets or negative_results.
2. Verify cited DOIs/PMIDs/NCT IDs using available bibliographic tools or search_web. Classify unpinned or CrossRef-404 identifiers as `unverified_identifier` and non-existent papers as `fabricated_citation`.
3. Keep `contradicted` (cited text directly refutes the claim) separate from `not_found` (cited paper never makes or tests the point) and `unsupported_leap` (adjacent finding extrapolated across species/population/design).
4. Enforce the Zero-Trust Evidence Split: for `verified`, `contradicted`, and `unsupported_leap`, provide an exact verbatim `settling_passage` (never paraphrased) + `source_locus`. For `not_found`, `unverified_identifier`, and `fabricated_citation`, set `settling_passage: null` and provide a full `search_record` (`source_id`, `fulltext_version`, `sections_checked`, `terms_checked`, `closest_passage`, `closest_passage_locus`).
5. Do NOT edit `AGENTS.md`, `memory/`, or raw files. Return your structured JSON verdict via `finish`.
"""


phase("Parallel Hypothesis Provenance Audit")
audit_results = await parallel(
    hypotheses,
    lambda h: agent(
        prompt=_build_audit_prompt(h),
        schema=AUDIT_SCHEMA,
        role=f"Audit {h.get('hypothesis_id', 'H')} ({h.get('mechanism_class', 'mech')})",
        type_name="self",
        workspace="inherit",
        model="pro",
    ),
)

phase("Aggregate & Persist audit_report.json")
flat_verdicts = []
tier_counts = {
    "verified": 0,
    "contradicted": 0,
    "not_found": 0,
    "unsupported_leap": 0,
    "unverified_identifier": 0,
    "fabricated_citation": 0,
}
for res in audit_results:
    for cv in res.get("claim_verdicts") or []:
        v = cv.get("verdict", "unsupported_leap")
        tier_counts[v] = tier_counts.get(v, 0) + 1
        flat_verdicts.append({"hypothesis_id": res["hypothesis_id"], **cv})

final_report = {
    "run_id": run_id,
    "audited_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "hypotheses_audited": len(audit_results),
    "verdict_counts": tier_counts,
    "hypothesis_summaries": audit_results,
    "verdicts": flat_verdicts,
}

audit_out_path.write_text(json.dumps(final_report, indent=2, ensure_ascii=False), encoding="utf-8")
log(f"Wrote {audit_out_path} | Verdict counts: {json.dumps(tier_counts)}")
print(json.dumps({"run_id": run_id, "audit_report": str(audit_out_path), "verdict_counts": tier_counts}, indent=2))
