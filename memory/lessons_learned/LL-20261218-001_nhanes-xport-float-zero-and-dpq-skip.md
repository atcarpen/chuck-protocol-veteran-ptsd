---
doc_id: "LL-20261218-001"
citation_key: "LL-20261218-001"
title: "NHANES SAS XPORT IBM Float-Zero Artifacts, DPQ Refused Codes, and DPQ100 Skip Pattern Hygiene"
date: "2026-12-18"
category: "statistical_method"
phase: "empirical_modeling"
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"
exposure_count: 2
recurrence_count: 2
graduated_to: ".agents/rules/03-scientific-code-and-data-qc.md"
superseded_by: ""
domain_tags: ["nhanes", "xport", "phq-9", "dpq100", "data-hygiene"]
key_entities: ["NHANES E-H", "DPQ010", "DPQ100", "WTMEC2YR", "wt8yr"]
---
# Lesson: NHANES SAS XPORT Float-Zero & DPQ100 Skip-Pattern Hygiene

## Causal Invariant {#sec-invariant}
`[LL-20261218-001]` ∵ Raw CDC NHANES `.xpt` SAS XPORT files encode numeric zero as IBM float noise (`~5.397e-79`), encode Refused/Don't Know as `7`/`9` in `DPQ010..100`, and skip `DPQ100` whenever `PHQ-9 = 0` → ∴ Always clamp `<1e-50` to `0.0`, map `7`/`9` to `NaN` prior to summing (`max PHQ-9 = 27.0`), and set `dpq100_clean = 0` when `phq9_total == 0` before computing functional impairment rates.

## Environment Check {#sec-env-check}
Verified directly across all four pooled NHANES cycles (`E`, `F`, `G`, `H` in `data/raw/nhanes/*.xpt`); inherent to NCHS SAS XPORT format, not a transient download issue.

## Empirical Verification {#sec-verification}
Enforced in `scripts/build_chuck_honor_study.py`; confirmed `max(DPQ010..100) == 3.0`, `max(phq9_total) == 27.0`, and `n = 2,511` complete veteran records in `data/processed/nhanes_veterans_analytic_cohort_2007_2014.csv`.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Graduated to `.agents/rules/03-scientific-code-and-data-qc.md` and pinned as `[P0-NHANES-01]` in `memory/ACTIVE_LEDGER.md`.
