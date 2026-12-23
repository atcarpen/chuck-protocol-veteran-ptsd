---
trigger: manual
description: "Pre-manuscript, pre-IRB pilot, and pre-release milestone audit rubric invoked manually before finalizing deliverables."
---
# Milestone Release & Pre-Submission Audit Rubric

Apply this checklist before releasing an IRB pilot protocol, external research brief, or updated deliverable for Chuck Honor / The Chuck Protocol:

1. **100% Claim-Support Provenance Coverage:**
   - Every factual and numerical claim originating from Co-Scientist Workbench has an explicit `verified` entry in `workbench_exports/runs/<run_id>/audit_report.json` (zero `unsupported_leap` or `fabricated_or_refuted` claims remaining in prose).
   - Every quantitative benchmark cited in support of a primary hypothesis is backed by `>= 2` independent primary sources or directly computed from federal/VA datasets in `@data/processed`.
2. **Code-to-Claim Stdout Parity:**
   - Re-verify every statistic (`O*NET` z-scores, `NHANES` weighted prevalences & HC3 regressions, `VA PTSD-Repository` completion % / EPC `d`, `ClinicalTrials.gov` counts) directly against `data/processed/results_summary.json` or fresh DuckDB/Python stdout logs.
3. **Audit-Closed Pre-Registration Compliance:**
   - Confirm reported primary endpoints, comparator arms, retention targets (`>= 80%` vs. `63.5%` VA Verbal TF mean), and multiple-testing corrections strictly match `@memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md`.
4. **Scientific Candor & Boundary Disclosures:**
   - Explicitly preserve cross-sectional NHANES limitations (no direct `PCL-5`/`CAPS-5` instrument, active mechanic `n = 58` multivariable power limits, healthy-worker selection, and the Criterion-E commercial-shop sleep/arousal dissociation).
5. **Confidentiality, OPSEC & Human Accountability:**
   - Confirm zero personal credentials, patient-identifiable data, or NDA-restricted terms appear in outbound briefs or deliverables, and ensure final scientific interpretation is reviewed and owned by the human author.
