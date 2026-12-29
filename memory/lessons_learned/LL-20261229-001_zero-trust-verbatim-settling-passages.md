---
doc_id: "LL-20261229-001"
citation_key: "LL-20261229-001"
title: "Zero-trust verbatim settling passages and absence search proofs in provenance audits"
date: "2026-12-29"
category: "rag_pipeline"
phase: "provenance_audit"
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"
exposure_count: 2
recurrence_count: 1
graduated_to: "reference/schemas/workbench_run_schema.json; .agents/rules/02-provenance-and-rag.md; .agents/agents/provenance-auditor.md; .agents/skills/workbench-handoff/scripts/unpack_workbench_run.py"
superseded_by: ""
domain_tags: ["research-ops", "provenance-audit", "open-science", "reproducibility"]
---
# Lesson: Zero-Trust Verbatim Settling Passages & Absence Search Proofs

## Causal Invariant {#sec-invariant}
`[LL-20261229-001]` ∵ A resolving CrossRef HTTP-200 DOI proves paper existence rather than claim entailment, and an auditor-written `rationale` still asks external readers to trust the auditor (as highlighted by external peer feedback on *The Chuck Protocol*'s 17 verified / 13 quarantined `RUN-20261222-02` audit) → ∴ Every verdict in `audit_report.json` MUST pair `rationale` with a programmatically substring-verified verbatim `settling_passage` and exact `source_locus`, plus a deterministic `absence_search_proof` (`source_id`, `corpus_scope`, `text_char_length`, `term_hit_counts`) whenever a claim fails by omission or scope leap, published alongside a human-readable `AUDIT_VERDICTS_*.md` ledger.

## Environment Check (Preventing False Scar Accretion) {#sec-env-check}
- Verified that `provenance_ledger.json` previously captured Co-Scientist's claimed `highlighted_span` while `audit_report.json` required only `rationale` (auditor paraphrase/summary), leaving a genuine verification gap rather than a transient tooling failure.

## Empirical Verification {#sec-verification}
- Upgraded `reference/schemas/workbench_run_schema.json`, `.agents/rules/02-provenance-and-rag.md`, `.agents/agents/provenance-auditor.md`, `scripts/workflows/audit_tournament.py`, `.agents/skills/workbench-handoff/scripts/unpack_workbench_run.py`, and `scripts/generate_care_checklist.py`.
- Backfilled all `30/30` verdicts in `workbench_exports/runs/RUN-20261222-02/audit_report.json` with exact primary-source substring verification and published `AUDIT_VERDICTS_30_CLAIMS.md`.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Already graduated directly into deterministic JSON schema enforcement (`reference/schemas/workbench_run_schema.json` + `unpack_workbench_run.py --validate`) and propagated across sibling research portfolio repositories.
