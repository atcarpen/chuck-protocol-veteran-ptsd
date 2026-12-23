---
doc_id: "NR-20261218-002"
citation_key: "NR-20261218-002"
title: "Refutation of Static Career-Trait Immunity Among Former/Non-Working Veteran Mechanics"
date: "2026-12-18"
category: "falsified_hypothesis"
evidence_tier: "internal_empirical"
kind: "negative_result"
status: "active"
domain_tags: ["nhanes", "anhedonia", "state-dependent", "mechanics", "criterion-d"]
key_entities: ["NHANES 2007-2014", "PHQ-9", "DPQ010", "DPQ100", "Criterion D"]
---
# Negative Result: Static Career-Trait Immunity Refuted in Former Veteran Mechanics

## Refutation Evidence {#sec-evidence}
In `data/processed/nhanes_veterans_analytic_cohort_2007_2014.csv` (`n = 2,511` U.S. veterans; `n = 227` career mechanics), splitting Career Veteran Mechanics (`NHANES Code 20`) into Currently Active (`n = 58`) vs. Former/Non-Working (`n = 144`) refutes the hypothesis that prior mechanical training alone confers permanent trait-level protection:
- **Former/Non-Working Mechanics (`n = 144`):** `6.8%` weighted moderate-to-severe distress (`PHQ-9 >= 10`), `0.67` Criterion-D Anhedonia+Mood, `30.2%` any anhedonia (`DPQ010 >= 1`), and `25.6%` functional impairment (`DPQ100 >= 1`).
- **Active Mechanics (`n = 58`) vs. Former Mechanics (`n = 144`):** Significantly lower Anhedonia (`Δ = -0.255, p = 0.0026`), Criterion-D Anhedonia+Mood (`Δ = -0.426, p = 0.0053`), Functional Impairment (`-12.2%, p = 0.0309`), and Severe Distress (`-7.0%, p = 0.0491`).
- **Adjusted Model 1 (`n = 2,369`, HC3 robust SEs):** `former_mechanic` drops to complete null on Criterion-D Anhedonia+Mood (`β = -0.047`, `SE = 0.125`, `p = 0.7100`), whereas `active_mechanic` retains directional protection (`β = -0.181`, `p = 0.1154`) and borderline severe-distress protection (`β = -2.91%`, `p = 0.0646`).

## Outbound Exclusion Rule (DO NOT RE-EXPLORE) {#sec-exclusion}
- **Exclusion Rule:** Do not propose hypotheses claiming past mechanical identity or career history confers static, lifelong protection after leaving the bay; design mechanisms and maintenance/booster schedules explicitly around ongoing **state-dependent active mechanical engagement**.
