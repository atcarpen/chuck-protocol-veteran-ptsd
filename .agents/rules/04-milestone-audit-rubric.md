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
6. **Preprint Server & PsyArXiv Pre-Moderation Gate (`LL-20261223-001`, Dec 2026 Policies):**
   - Run `python scripts/lint_psyarxiv_readiness.py <manuscript.md>` before submitting any future psychology manuscript to PsyArXiv (must return `"status": "PASS"`):
     - **Early Ethics & Originating IRB/ERB Oversight:** Place a dedicated `## Ethics & IRB Oversight` section near the front of the manuscript (Page 1 / start of Methods) citing originating institutional IRB/ERB protocol numbers for secondary human microdata (e.g., CDC NCHS ERB Protocols `#2005-06` and `#2011-17` for NHANES 2007–2014) or an institutional/independent IRB determination docket for non-federal secondary or primary human data, while explicitly separating aggregate study/occupation metadata (zero individual records).
     - **Genre Separation (No Prohibited Protocols / Study Plans):** Never bundle a prospective trial protocol, proposal, or study plan into a PsyArXiv preprint title/manuscript unless formatted strictly as a **Stage 1 Registered Report**. Submit a pure, complete APA 7th empirical research report (`Abstract`, `Introduction`, `Methods`, `Results`, `Discussion`, `References`) and host prospective study plans separately on **OSF Registrations** or **Zenodo** (linked from the preprint's Statements).
     - **Public Scholar Contact Email on Title Page:** Include a dedicated **public scholar correspondence email alias** (supplied via untracked environment variable `PUBLIC_SCHOLAR_CONTACT_EMAIL`—never exposing a personal login email in tracked Git files) right on the Title Page.
     - **Persistent Dataset & Code Citations in `References`:** Cite every dataset and code repository both in text and as formal APA 7th entries with persistent identifiers (DOIs) inside `## References`.
     - **Responsible AI (CARE + PNAS) & CRediT Compliance:** Place substantive AI disclosures inside **Materials and Methods** (PNAS Policy #2) naming exact tools, model versions, **dates of usage** (`CARE #7`), 4-dimension human Quality Control checks (*Correctness, Reasoning, Relevance, Professional Quality*; `CARE #3`), and Bias Mitigation (`CARE #5`). Never list AI tools as authors (PNAS #1), never paste direct unedited AI-generated prose (`CARE #4`), never use generative AI to create or alter research data figures (PNAS #3), include CRediT roles, and generate/link a completed 8-principle report via `python scripts/generate_care_checklist.py` (`Knoechel et al., 2024; doi:10.31234/osf.io/g3m5f`). Ensure exact verbatim parity between manuscript and submission metadata (Title, Author order, Abstract).
