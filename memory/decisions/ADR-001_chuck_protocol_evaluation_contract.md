---
doc_id: "ADR-001"
citation_key: "ADR-001"
title: "Audit-Closed Pre-Registration Contract for The Chuck Protocol Pilot RCT & Local Empirical Validation"
date: "2026-12-22"
evidence_tier: "internal_empirical"
kind: "adr"
status: "active"
domain_tags: ["preregistration", "chuck-protocol", "ptsd", "pilot-rct", "evaluation-contract"]
key_entities: ["PCL-5", "PHQ-9", "DPQ010", "WHODAS 2.0", "ISI", "HRV", "DHEA/cortisol", "EMA", "Benjamini-Hochberg FDR"]
---
# ADR-001: Audit-Closed Pre-Registration Contract — "The Chuck Protocol"

## Context & Problem Statement {#sec-context}
Autonomous hypothesis tournaments and Computational Discovery / ERA loops naturally overfit exploratory metrics unless endpoints, active controls, and multiple-testing rules are frozen beforehand. This ADR locks the evaluation contract governing both Co-Scientist Workbench steering runs and local validation experiments for **The Chuck Protocol** (structured mechanical diagnostics & restoration for U.S. veterans with PTSD).

## Frozen 3-Arm Pilot Trial Architecture {#sec-trial-arms}
- **Population:** U.S. military veterans with probable or clinician-confirmed PTSD (`PCL-5 >= 33`), stratified by prior trauma-therapy dropout or treatment reluctance.
- **Format & Dose:** 8-week structured small-engine / classic-automotive diagnostic & restoration workshop (`2` sessions/week, `120` min/session; community college auto bays, VA recreational therapy bays, or veteran makerspaces).
- **Arm A (Full Chuck Protocol):** Structured fault-tree troubleshooting + 3D bimanual disassembly/precision repair + verifiable functional payoff (engine firing/idling cleanly) in a 4–6 veteran shoulder-to-shoulder bay.
- **Arm B (Active Physical / Repetitive Shop Control):** Equal contact hours, equal peer social time, equal physical exertion (repetitive shop prep/cleaning or aerobic movement) *without* deterministic diagnostic fault-trees or precision assembly.
- **Arm C (Treatment-as-Usual / Standard VA Waitlist Bridge):** Captures baseline care retention and crossover feasibility.

## Frozen Primary, Mechanistic & Statistical Acceptance Gates {#sec-frozen-gates}
1. **Primary Feasibility / Retention Endpoint (`H4`):** Workshop completion rate target **`>= 80.0%`**, benchmarked against the VA `PTSD-Repository` Military/Veteran Verbal Trauma-Focused Psychotherapy mean of **`63.5%`** (`n = 88` arms; `36.5%` dropout). Secondary `H4` gate: downstream `PE`/`CPT`/`EMDR` initiation and completion among treatment-avoidant veterans at Week 16.
2. **Primary Clinical Efficacy Endpoints (Weeks 0, 4, 8, 16):**
   - Total `PCL-5` change AND **pre-specified separate DSM-5 subscale deltas (`Criteria B, C, D, E`)** to directly test mechanistic dissociation (`H1` Criterion B intrusions, `H2` Criterion D anhedonia/numbing, `H3` Criterion E hyperarousal/sleep, `H4` Criterion C avoidance).
   - `PHQ-9` total + `DPQ010` anhedonia item + `WHODAS 2.0` functioning + `ISI` Insomnia Severity Index.
3. **Objective Biomarker & Mechanistic Gates:**
   - `H1`: Daily smartphone EMA intrusive-memory diary counts during 48-hour post-session windows.
   - `H2`: Pre/post salivary DHEA-to-cortisol ratio + behavioral effort-reward sensitivity.
   - `H3`: Wearable nocturnal HRV (RMSSD) and sleep efficiency testing whether non-commercial self-paced shop work resolves the commercial NHANES Criterion-E ceiling (`0.85`).
4. **Statistical & Reproducibility Contract (Local Models & ERA Code):**
   - Deterministic RNG seed (`seed = 42`), intention-to-treat (ITT) primary analysis with explicit missing-denominator reporting, HC3 heteroskedasticity-robust SEs on survey regressions (`NHANES wt8yr`), and **Benjamini-Hochberg FDR (`q < 0.05`)** across multi-subscale secondary/exploratory comparisons.
   - No post-hoc metric switching or exclusion of null/unfavorable arms; any ERA computational candidate must beat frozen holdout splits before promotion.
