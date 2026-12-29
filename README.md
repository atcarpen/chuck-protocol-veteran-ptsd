# The Chuck Protocol: Skilled Mechanical & Kinesthetic Engagement as a High-Retention Behavioral Bridge for U.S. Veterans with PTSD

**Author:** Aaron Thomas Carpenter, MBA, PMP — Independent Researcher, Greenfield, Indiana, USA  
**ORCID:** [0009-0006-0733-6414](https://orcid.org/0009-0006-0733-6414) · **OSF Profile:** [osf.io/skerx](https://osf.io/skerx/)  
**Zenodo DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25578259.svg)](https://doi.org/10.5281/zenodo.25578259) *(Concept DOI: https://doi.org/10.5281/zenodo.25578258)*  
**Dedication:** Dedicated in honor of **Chuck Loukinas**, U.S. military veteran and master mechanic.  
**Repository:** `https://github.com/atcarpen/chuck-protocol-veteran-ptsd`  
**Licenses:** Code under [MIT](LICENSE) · Manuscript, processed datasets, and figures under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)

---

## Executive Summary of Verified Empirical Priors

Across three publicly available U.S. federal and clinical datasets analyzed reproducibly in pure Python, this study establishes the empirical rationale for **The Chuck Protocol**—an audit-closed, 8-week quiet, dry benchtop small-engine pilot randomized controlled trial (RCT) blueprint positioned as a low-stigma behavioral engagement bridge into evidence-based VA PTSD care (not a replacement for Prolonged Exposure or Cognitive Processing Therapy):

| Federal / Clinical Source | Scope & Design | Verified Headline Finding |
| :--- | :--- | :--- |
| **U.S. Dept. of Labor O*NET 29.1** | Importance ratings across all 22 SOC major occupational groups | Mechanics & Repair Technicians (`SOC 49` / `NHANES Code 20`) rank **#1 of 22** simultaneously on Deterministic Mechanical Diagnostic Mastery (`z = +2.44`), Bimanual Kinesthetic & 3D Visuospatial Precision (`z = +1.63`), and Composite Mechanic Skill (`z = +2.04`), with lower gross physical labor (`z = +1.04`) than Construction (`+1.52`) or Farming (`+1.28`). |
| **VA National Center for PTSD Repository + ClinicalTrials.gov API v2** | All `622` RCTs (`1,373` intervention arms) + `24` curated hands-on veteran PTSD pilots (`ptsdpubs_id` study-clustered `CR1` & enrollment-weighted models) | **0 / 1,373** VA RCT arms (`0.0%`) and **0 / 24** ClinicalTrials.gov pilots evaluate mechanical trades. In Veteran/Military-Only RCTs (`85` arms / `69` studies), enrollment-weighted Verbal Trauma-Focused completion is **59.2%** (`40.8%` dropout), while **Active Embodied (`+21.5 pp`, `p < 0.0001`)** and **Visuospatial/Somatic (`+24.5 pp`, `p = 0.0007`)** arms achieve superior retention with comparable PTSD reduction (unweighted Military/Veteran means: `63.5%` vs. `80.3%` and `87.1%`). |
| **CDC NHANES 2007–2014 (Cycles E–H)** | `N = 24,729` adults; `n = 2,630` U.S. veterans; `n = 2,511` complete PHQ-9 & occupation history (exact NCHS Taylor-linearized `60` strata, `124` PSUs, `N = 39,166` MEC design universe, `df = 64`) | Active veteran mechanics (`n = 58`) report lower severe distress (**1.4%** vs. **6.8%**, Taylor `p = 0.0260`), lower anhedonia (**0.26** vs. **0.67**, Taylor `p = 0.0054`), lower Criterion-D analog (`p = 0.0113`), and lower functional impairment (`p = 0.0261`) than non-working former mechanics (`n = 144`), while adjusted multivariable contrasts attenuate (`p = 0.0708`) and Criterion-E sleep/arousal remains elevated (`0.85`). |

---

## Key Repository Files

- **Preprint Manuscript (Print-Ready PDF, 13 pages, `215`-word abstract, 3 inline 300-DPI figures):** [manuscript/The_Chuck_Protocol_Manuscript.pdf](manuscript/The_Chuck_Protocol_Manuscript.pdf) (permanently archived at Zenodo DOI: https://doi.org/10.5281/zenodo.25578259)
- **Manuscript Sources:** [manuscript/The_Chuck_Protocol_Manuscript.md](manuscript/The_Chuck_Protocol_Manuscript.md) · [manuscript/The_Chuck_Protocol_Manuscript.docx](manuscript/The_Chuck_Protocol_Manuscript.docx) · [manuscript/references_verified.bib](manuscript/references_verified.bib) (`27/27` CrossRef HTTP-200 verified APA 7th references)
- **Pre-Registered Pilot RCT Evaluation Contract (`ADR-001`):** [memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md](memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md)
- **Processed Analytic & Sensitivity Datasets:** [data/processed/](data/processed/) (`6` processed CSV tables + `results_summary.json` + [sensitivity_checks_summary.json](data/processed/sensitivity_checks_summary.json); raw federal files auto-download via the pipeline script)
- **Vector & 300-DPI Figures:** [figures/](figures/) (`SVG` & `*_300dpi.png`) · [manuscript/figures_png/](manuscript/figures_png/) (`PNG`)
- **Independent Two-Stage Provenance Audits (v2 Zero-Trust Verbatim Passages + Versioned Search Records):** [workbench_exports/runs/RUN-20261222-02/AUDIT_VERDICTS_30_CLAIMS.md](workbench_exports/runs/RUN-20261222-02/AUDIT_VERDICTS_30_CLAIMS.md) (human-readable ledger of all `13` failed claims split across `contradicted`, `not_found`, `unsupported_leap`, and `unverified_identifier` + `17` verified claims) · [workbench_exports/runs/RUN-20261222-02/audit_report.json](workbench_exports/runs/RUN-20261222-02/audit_report.json) · [workbench_exports/runs/RUN-20261222-01/audit_report.json](workbench_exports/runs/RUN-20261222-01/audit_report.json)
- **Interactive Browser Data Explorer:** [Chuck_Honor_Interactive_Data_Explorer.html](Chuck_Honor_Interactive_Data_Explorer.html)

---

## Deterministic Reproduction

All raw federal datasets (`O*NET 29.1`, `CDC NHANES 2007–2014`, `VA PTSD-Repository`, `ClinicalTrials.gov`) are fetched reproducibly into `data/raw/` (gitignored to keep the repository lightweight) and transformed into `data/processed/`, `figures/`, and `manuscript/`:

```bash
# 1. Fetch public federal datasets (if not cached in data/raw/) and compute primary tables & SVG figures
python scripts/build_chuck_honor_study.py

# 2. Run NCHS Taylor-linearized (60 strata, 124 PSUs) & VA CR1 study-clustered sensitivity checks + 300-DPI PNGs
python scripts/run_publication_sensitivity_checks.py

# 3. Rebuild publication-hardened Markdown, DOCX, 13-page PDF, and 27/27 verified APA 7th BibTeX
python scripts/build_verified_manuscript.py

# 4. Sync copy-paste open-science submission kit and Zenodo replication zip
python scripts/build_publication_prep_kit.py
```

---

## Ethics, IRB Exemption & AI Provenance Disclosure

- **Ethics & IRB Exemption (`45 CFR 46.104(d)(4)`):** All empirical analyses rely exclusively on publicly available, de-identified U.S. federal datasets (`O*NET 29.1`, `CDC NHANES 2007–2014`, `VA PTSD-Repository`, and `ClinicalTrials.gov`), which are exempt from Institutional Review Board review under `45 CFR 46.104(d)(4)`. The proposed "Chuck Protocol" pilot RCT blueprint (`ADR-001`) involves zero human-subjects enrollment prior to formal VA/academic IRB review and clinical oversight.
- **AI Research-Support Transparency (ICMJE / COPE):** Google AI Co-Scientist Workbench and Google Antigravity were used as research-support tools for literature synthesis, hypothesis exploration, and provenance-quarantined audit workflows. All statistical analyses, two-stage citation and claim-entailment audits (`27/27` CrossRef-verified DOIs; zero unverified LLM claims promoted), and final manuscript decisions were executed and verified by the human author.
- **Citation:** Use GitHub's **"Cite this repository"** button (powered by [CITATION.cff](CITATION.cff)) or import [manuscript/references_verified.bib](manuscript/references_verified.bib). Automatic Zenodo archival metadata is configured in [.zenodo.json](.zenodo.json).
