---
doc_id: "meta-2026-chuck-honor-datasets"
citation_key: "ChuckHonorDatasets2026"
title: "Data Dictionary & DuckDB View Reference for Chuck Honor Processed Datasets"
authors: ["Carpenter, Aaron Thomas"]
year: 2026
venue: "Workspace Processed Data Catalog"
evidence_tier: "internal_empirical"
kind: "dataset_meta"
status: "active"
domain_tags: ["datadict", "duckdb", "onet", "nhanes", "va-ptsd-repository", "clinicaltrials"]
key_entities: ["wt8yr", "PHQ-9", "DPQ010", "DPQ100", "SOC 49", "NHANES Code 20", "EPC SMD"]
ingested_at: "2026-12-22"
---
# Chuck Honor Datasets Data Dictionary (DuckDB SQL Views)

> **Tabular Hygiene Rule:** Never dump raw CSV files into prompt context or vector RAG. Query all tables below deterministically via `local-hybrid-rag` (`query_tabular_sql`) or `uv run --project tools/local_rag_mcp python tools/local_rag_mcp/cli.py sql "<SELECT ...>"`.

## 1. `onet_22_occupations_mechanic_skill_signature` (`data/processed/onet_22_occupations_mechanic_skill_signature.csv`, 22 rows) {#sec-onet-table}
- **Granularity:** All 22 civilian 2-digit SOC major occupational groups mapped 1-to-1 to CDC NHANES public occupation codes `1–22`.
- **Key Columns:** `occ_code` (1–22; `20` = Mechanics & Repair), `soc2` (`49`), `occupation_group`, `short_label`, `diagnostic_troubleshooting_z`, `kinesthetic_visuospatial_z`, `gross_physical_labor_z`, `mechanic_composite_z`, `net_skill_over_brute_labor_z`, `rank_mechanic_composite`, `rank_diagnostic`, `rank_kinesthetic`, plus 15 raw (`raw_*`, 1–5 IM scale) and z-scored (`z_*`) O*NET 29.1 indicators.

## 2. `nhanes_veterans_analytic_cohort_2007_2014` (`data/processed/nhanes_veterans_analytic_cohort_2007_2014.csv`, 2,511 rows) {#sec-nhanes-cohort}
- **Granularity:** Individual U.S. military veterans from pooled NHANES waves `E–H` (`2007–2014`) with complete PHQ-9 and occupation history.
- **Survey Weight:** `wt8yr` (`WTMEC2YR / 4.0`). Always compute weighted means/prevalences using `wt8yr` and report unweighted `n`.
- **Key Columns:** `SEQN`, `cycle` (`E`/`F`/`G`/`H`), `age`, `male`, `pir` (Poverty-Income Ratio), `college_plus`, `wt8yr`, `currently_working`, `curr_occ`, `curr_occ_label`, `career_occ`, `career_occ_label`, `career_tier`, `curr_tier`, `phq9_total` (0–27), `mod_severe_distress` (`PHQ-9 >= 10`), `anhedonia_score` (`DPQ010`, 0–3), `anhedonia_any`, `crit_d_anhedonia_mood` (`DPQ010 + DPQ020`, 0–6), `crit_e_arousal_sleep_conc` (`DPQ030 + DPQ070 + DPQ080`, 0–9), `sleep_disturbance`, `concentration_difficulty`, `psychomotor_dysreg`, `dpq100_clean` (0–3 with skip pattern enforced), `func_impairment_any`, plus merged O*NET skill z-scores (`career_*_z`, `curr_*_z`).

## 3. `nhanes_veterans_by_occupation_summary` (`data/processed/nhanes_veterans_by_occupation_summary.csv`, 22 rows) {#sec-nhanes-occ-summary}
- **Granularity:** Occupation-group summary (`occ_code` `1–22`) combining O*NET z-scores with unweighted and `wt8yr`-weighted veteran career/active mental health metrics (`vet_career_n`, `vet_active_n`, `vet_active_phq9_wt`, `vet_active_crit_d_wt`, `vet_active_crit_e_wt`, `vet_active_anhedonia_pct_wt`, `vet_active_modsev_pct_wt`, `vet_active_func_imp_pct_wt`, `nonvet_active_n`, `nonvet_active_phq9_wt`).

## 4. `va_ptsd_repository_arms_classified` (`data/processed/va_ptsd_repository_arms_classified.csv`, 1,373 rows) {#sec-va-arms}
- **Granularity:** Arm-level records from `622` randomized controlled trials in the official VA National Center for PTSD `PTSD-Repository`.
- **Key Columns:** `study_id`, `ptsdpubs_id`, `author_year`, `study_publication_year`, `military_status`, `is_military_veteran` (`565` Mil/Vet-including arms), `study_class`, `modality_tier`, `ncptsd_treatment_name`, `treatment_name`, `cih`, `psychotherapy`, `pharmacotherapy`, `arm_n`, `completion_pct`, `adherence_pct`, `within_smd_mean` (sign-harmonized AHRQ EPC Cohen's `d`, positive = improvement), `within_smd_median`, `remission_pct`.

## 5. `va_ptsd_repository_modality_summary` (`data/processed/va_ptsd_repository_modality_summary.csv`, 24 rows) {#sec-va-summary}
- **Granularity:** Modality-tier aggregates across scopes (`All RCT Arms`, `Military/Veteran-Including`, `Civilian Only`).
- **Key Columns:** `scope`, `modality_tier`, `n_arms`, `pct_of_scope_arms`, `total_randomized_n`, `completion_n_arms`, `completion_mean_pct`, `completion_median_pct`, `dropout_implied_pct`, `within_smd_n_arms`, `within_smd_mean`, `within_smd_median`, `remission_n_arms`, `remission_mean_pct`.

## 6. `clinicaltrials_veteran_hands_on_pilots` (`data/processed/clinicaltrials_veteran_hands_on_pilots.csv`, 24 rows) {#sec-ctgov}
- **Granularity:** Audited `ClinicalTrials.gov API v2` veteran hands-on PTSD trials (explicitly excluding `VA-CRAFT` family-training false positives; `0` skilled mechanical/trade trials).
- **Key Columns:** `nct_id`, `category`, `status`, `enrollment`, `start_year`, `sponsor`, `brief_title`, `interventions`.
