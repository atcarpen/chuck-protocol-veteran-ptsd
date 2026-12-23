---
packet_id: "2026-12-22_steer-001_chuck-protocol"
created_date: "2026-12-22"
target_surface: "https://labs.google.com/science/workbench/projects"
compute_tier: "deep-tournament"
adr_contract: "memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md"
staged_file_count: 4
confidentiality_audit: "passed"
---
# Outbound Co-Scientist Workbench Steering Packet: 001_chuck-protocol

> **Operator Note:** Confirm human approval before submitting to `https://labs.google.com/science/workbench/projects` (`compute_tier: deep-tournament`). Note that Co-Scientist's `Hypothesis Generation` runner attaches `.md` briefings directly (not raw `.csv`/`.json`). Extract the top **3–5 distinct mechanism-class hypotheses** from `cosci/run-<N>/high-potential/` + `ranking.html` plus `Provenance Beta` / `knowledge.md` attributions into `workbench_exports/runs/`.

## 1. Calibrated Goal & Steerable Compute Directive
- **Requested Workbench Mode:** `deep-tournament` (Generate -> Reflection Critique -> Pairwise Elo Debate -> Proximity Clustering -> Evolution).
- **Mandatory Mechanistic Coverage:** Evaluate competing hypotheses across Visuospatial–Motor Reconsolidation Interference (`H1`, Criterion B), Effort-Driven Reward Restoration (`H2`, Criterion D), Deterministic Causal Control vs. Commercial Shop Confounding (`H3`, Criterion E dissociation), and Shoulder-to-Shoulder Engagement Bridge (`H4`, Criterion C / 36.5% talk-therapy dropout).

RESEARCH GOAL:
Investigate the neurobiological, cognitive, and clinical mechanisms by which structured, skilled mechanical and kinesthetic training (specifically diagnostic troubleshooting, precision bimanual disassembly/reassembly, and restoration of engines/mechanical systems) may ease Post-Traumatic Stress Disorder (PTSD) symptoms and drastically reduce treatment dropout among military veterans.

CO-SCIENTIST TASKS (GENERATE -> DEBATE -> TOURNAMENT EVOLVE):
1. Generate and tournament-rank mechanistic hypotheses explaining (a) why active mechanical engagement selectively buffers anhedonia/Criterion D and severe distress, (b) why protection disappears once veterans stop working in the trade, and (c) why Criterion-E sleep/arousal does not drop in commercial shop work—and whether non-commercial therapeutic mechanical sessions overcome that ceiling.
2. Identify the minimal active cognitive-neurobiological "dose" (3D visuospatial disassembly vs. deterministic fault-tree diagnostics vs. bimanual tactile torque vs. shoulder-to-shoulder peer co-regulation) using a factorial dismantling framework.
3. Design an actionable, low-cost, IRB-feasible 8-week pilot RCT ("The Chuck Protocol") testing Structured Mechanical Diagnostics & Small-Engine/Automotive Restoration as an adjunct to (or engagement bridge into) evidence-based PTSD care for U.S. veterans, specifying exact active controls, PCL-5 subscale primary endpoints, dropout/retention targets (>80%), and objective biomarkers (HRV, diurnal cortisol/DHEA, ecological momentary assessment of intrusive memories).

## 2. Empirical Outcome Deltas & Baseline Priors
BACKGROUND & EMPIRICAL PRIORS (PRE-COMPUTED FROM FEDERAL & VA DATASETS):
1. Structural Skill Uniqueness (U.S. Dept. of Labor O*NET 29.1, 22 SOC Major Groups):
   - Installation, Maintenance, & Repair Occupations (Mechanics/Technicians, SOC 49 / NHANES Code 20) rank #1 of 22 U.S. occupation groups simultaneously on Deterministic Mechanical Diagnostic & Troubleshooting Mastery (z = +2.44), Bimanual Kinesthetic & 3D Visuospatial Precision including mental rotation/Visualization (z = +1.63), and Composite Mechanic Skill (z = +2.04), while scoring substantially lower on brute Gross Physical Labor (z = +1.04) than Construction (z = +1.77) or Farming (z = +1.87).

2. Clinical Trial White-Space Gap & Retention Bottleneck (VA National Center for PTSD Standardized Data Repository: 622 RCTs, 1,373 intervention arms; Military/Veteran-including = 565 arms; plus ClinicalTrials.gov scan):
   - Exactly 0 of 1,373 VA PTSD-Repository RCT arms (0.0%) and 0 of 24 curated hands-on veteran PTSD trials on ClinicalTrials.gov test skilled mechanical, automotive, or trade-restoration interventions.
   - In Military/Veteran RCTs, Verbal Trauma-Focused Psychotherapy (PE, CPT, TF-CBT; n=88 arms reporting completion) achieves large PTSD reductions (AHRQ EPC Cohen's d = +1.35, 43.9% diagnostic remission) but suffers 36.5% dropout (mean completion = 63.5%).
   - By contrast, the two clinical modality families whose active ingredients mechanical craft directly fuses achieve significantly higher veteran completion with comparable efficacy:
     * Visuospatial / Somatic / Dual-Task (EMDR, somatic, biofeedback, VR): 87.1% completion (+23.6 pp vs. Verbal TF, Welch p = <0.0001), EPC d = +1.10 (p = 0.3342), 50.3% diagnostic remission.
     * Active Embodied / Physical / Skill-Based (exercise, yoga, service-dog training, behavioral activation, outdoor): 80.3% completion (+16.8 pp vs. Verbal TF, Welch p = 0.0012), EPC d = +1.14 (p = 0.3188), 44.1% diagnostic remission.

3. Real-World U.S. Veteran Symptom-Cluster Priors & Anomaly (CDC NHANES 2007-2014, n=2,511 U.S. Veterans; n=227 Career Veteran Mechanics):
   - Survey-weighted Active Veteran Mechanics (n=58) exhibit the lowest prevalence of moderate-to-severe distress (PHQ-9 >= 10: 1.4% vs. 3.0% other active blue-collar, 3.8% active white-collar, and 6.8% former/non-working mechanics), lowest DSM-5 Criterion-D analog Anhedonia+Mood (0.26 vs. 0.40 / 0.38 / 0.67), and lowest functional impairment (9.4% vs. 11.3% / 11.2% / 25.6%).
   - Active vs. Former/Non-Working Mechanics differ significantly on Anhedonia (p = 0.0026), Criterion-D Anhedonia+Mood (p = 0.0053), Functional Impairment (p = 0.0309), and Moderate-to-Severe Distress (p = 0.0491).
   - KEY EMPIRICAL PUZZLE TO RESOLVE: In multivariable models adjusting for age, sex, income, active employment, and physical labor (n=2,369), Active Mechanics retain a protective trend on moderate-to-severe distress (beta = -2.9 pp, p = 0.0646) and Criterion-D anhedonia (beta = -0.18, p = 0.1154), whereas Former/Non-Working Mechanics show zero residual protection (beta = -0.05, p = 0.7100). Yet Active Mechanics show NO reduction in Criterion-E analog Sleep/Concentration/Psychomotor items (0.85 vs. 0.67 other blue-collar).

## 3. Hard Negative Constraints (`DO NOT RE-EXPLORE`)
- **[NR-20261218-001] Exclude VA-CRAFT Acronym and MVA/VR Vehicle Trauma False Positives from Mechanical Craft RCT Counts:** Never cite `VA-CRAFT` trials or motor-vehicle-accident / VR humvee exposure studies (`ehlers2003`, `sloan2012`, `vantwoutfrank2024`) as prior RCTs of mechanical or craft-trade PTSD therapy; treat the skilled mechanical trade RCT evidence base strictly as `0 / 1,373` arms.
- **[NR-20261218-002] Refutation of Static Career-Trait Immunity Among Former/Non-Working Veteran Mechanics:** Do not propose hypotheses claiming past mechanical identity or career history confers static, lifelong protection after leaving the bay; design mechanisms and maintenance/booster schedules explicitly around ongoing **state-dependent active mechanical engagement**.

## 4. Frozen Optimization & Evaluation Contract (`memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md`)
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

## 5. Staged Supporting Uploads (`<= 20` files, `<= 100 MiB` total)
- `data/processed/onet_22_occupations_mechanic_skill_signature.csv` (7.5 KiB)
- `data/processed/nhanes_veterans_by_occupation_summary.csv` (3.7 KiB)
- `data/processed/va_ptsd_repository_modality_summary.csv` (2.8 KiB)
- `data/processed/clinicaltrials_veteran_hands_on_pilots.csv` (6.0 KiB)
