---
doc_id: "LL-20261229-001"
citation_key: "LL-20261229-001"
title: "Zero-trust provenance v2: separating contradicted passages from versioned not_found search records"
date: "2026-12-29"
category: "rag_pipeline"
phase: "provenance_audit"
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"
exposure_count: 3
recurrence_count: 2
graduated_to: "reference/schemas/workbench_run_schema.json; .agents/rules/02-provenance-and-rag.md; .agents/agents/provenance-auditor.md; .agents/skills/workbench-handoff/scripts/unpack_workbench_run.py"
superseded_by: ""
domain_tags: ["research-ops", "provenance-audit", "open-science", "reproducibility"]
---
# Lesson: Zero-Trust Provenance v2 — Contradicted Passages vs. Versioned Not-Found Search Records

## Causal Invariant {#sec-invariant}
`[LL-20261229-001]` ∵ A resolving CrossRef HTTP-200 DOI proves paper existence rather than entailment, auditor summaries still require trusting the auditor, and forcing a pseudo-`settling_passage` onto a paper that never makes the claimed point conflates contradiction with omission → ∴ Every `audit_report.json` MUST separate `contradicted` (backed by an explicit refuting verbatim `settling_passage`) from `not_found` (`settling_passage: null`, backed strictly by a versioned `search_record` logging `fulltext_version`, `sections_checked`, `terms_checked`, `closest_passage`, and `closest_passage_locus`) alongside cross-population/design `unsupported_leap`, `unverified_identifier`, and `fabricated_citation`.

## Environment Check (Preventing False Scar Accretion) {#sec-env-check}
- Verified across all 30 claims in `RUN-20261222-02`: splitting the 13 quarantined claims cleanly separated `3` `contradicted` (`CLM-12`, `CLM-23`, `CLM-25`), `6` `not_found` (`CLM-02`, `CLM-05`, `CLM-06`, `CLM-08`, `CLM-15`, `CLM-19`), `3` `unsupported_leap` (`CLM-09`, `CLM-17`, `CLM-18`), and `1` `unverified_identifier` (`CLM-07`), preventing any closest-scope quote or uncited-paper quote from masquerading as a `settling_passage`.

## Empirical Verification {#sec-verification}
- Upgraded `reference/schemas/workbench_run_schema.json`, `.agents/rules/02-provenance-and-rag.md`, `.agents/agents/provenance-auditor.md`, `scripts/workflows/audit_tournament.py`, `.agents/skills/workbench-handoff/scripts/unpack_workbench_run.py`, `scripts/generate_care_checklist.py`, and `scripts/backfill_and_verify_settling_passages.py` (`23/23` exact verbatim `settling_passage` substrings + `13/13` exact verbatim `search_record.closest_passage` substrings verified).

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Graduated directly into deterministic JSON schema enforcement (`unpack_workbench_run.py --validate`) and propagated across Chuck Protocol, OSHA Industrial Injury Severity, and Prostate Cancer Research workspaces.
