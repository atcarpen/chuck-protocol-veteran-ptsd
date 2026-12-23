# Google Co-Scientist Seed Packet: "The Chuck Protocol"
## Skilled Mechanical & Kinesthetic Engagement for PTSD Symptom Easement in U.S. Veterans

> **How to Use This Packet:** Copy **Section 1** directly into Google Co-Scientist (*Gemini for Science / Co-Scientist Workbench / Gemini Enterprise*) as your Research Goal prompt, and paste or attach **Sections 2–4** (plus the CSVs in `data/processed/`) as your baseline empirical evidence and falsifiable design constraints. Every figure below is computed directly from `O*NET 29.1`, `CDC NHANES 2007–2014`, `VA PTSD-Repository`, and `ClinicalTrials.gov` (`results_summary.json`, `2026-12-18T03:46:52Z`).

---

## Section 1: Copy-Paste Master Prompt for Google Co-Scientist

```text
RESEARCH GOAL:
Investigate the neurobiological, cognitive, and clinical mechanisms by which structured, skilled mechanical and kinesthetic training (specifically diagnostic troubleshooting, precision bimanual disassembly/reassembly, and restoration of engines/mechanical systems) may ease Post-Traumatic Stress Disorder (PTSD) symptoms and drastically reduce treatment dropout among military veterans.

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

CO-SCIENTIST TASKS (GENERATE -> DEBATE -> TOURNAMENT EVOLVE):
1. Generate and tournament-rank mechanistic hypotheses explaining (a) why active mechanical engagement selectively buffers anhedonia/Criterion D and severe distress, (b) why protection disappears once veterans stop working in the trade, and (c) why Criterion-E sleep/arousal does not drop in commercial shop work—and whether non-commercial therapeutic mechanical sessions overcome that ceiling.
2. Identify the minimal active cognitive-neurobiological "dose" (3D visuospatial disassembly vs. deterministic fault-tree diagnostics vs. bimanual tactile torque vs. shoulder-to-shoulder peer co-regulation) using a factorial dismantling framework.
3. Design an actionable, low-cost, IRB-feasible 8-week pilot RCT ("The Chuck Protocol") testing Structured Mechanical Diagnostics & Small-Engine/Automotive Restoration as an adjunct to (or engagement bridge into) evidence-based PTSD care for U.S. veterans, specifying exact active controls, PCL-5 subscale primary endpoints, dropout/retention targets (>80%), and objective biomarkers (HRV, diurnal cortisol/DHEA, ecological momentary assessment of intrusive memories).
```

---

## Section 2: Compact Empirical Evidence Matrix (Conditioning Data)

### 2A. Cross-Dataset Empirical Summary

| Evidence Stream | Key Metric | Mechanics / Target Modality | Primary Comparator | Statistical Contrast |
| :--- | :--- | :---: | :---: | :--- |
| **`O*NET 29.1`** (22 SOC Groups) | Diagnostic Troubleshooting $z$ | **+2.44 (#1 of 22)** | Construction (+1.35), Production (+1.02) | Highest diagnostic-to-brute-labor ratio ($\Delta z = +1.00$) |
| **`O*NET 29.1`** (22 SOC Groups) | Kinesthetic + 3D Visuospatial $z$ | **+1.63 (#1 of 22)** | Construction (+1.44), Production (+1.44) | Combines 3D *Visualization* + bimanual dexterity |
| **`VA PTSD-Repository`** (`1,373` Arms) | Skilled Mechanical / Craft RCTs | **0 arms (0.0%)** | Verbal TF (95 Mil/Vet arms) | Complete RCT white-space gap (0 ClinicalTrials.gov too) |
| **`VA PTSD-Repository`** (Mil/Vet) | Treatment Completion % | Visuospatial **87.1%** · Embodied **80.3%** | Verbal Trauma-Focused **63.5%** | **+23.6 pp ($p < 0.0001$)** · **+16.8 pp ($p = 0.0012$)** |
| **`VA PTSD-Repository`** (Mil/Vet) | Within-Arm PTSD Reduction (EPC $d$) | Visuospatial **+1.10** · Embodied **+1.14** | Verbal Trauma-Focused **+1.35** | Non-significant gap ($p = 0.33$ / $p = 0.32$); comparable remission (44–50%) |
| **`NHANES 2007–2014`** (Veterans) | Mod-Severe Distress (`PHQ-9 ≥ 10`, wt) | Active Mechanics **1.4%** | Other Blue-Collar **3.0%** · Former Mech **6.8%** | Active vs. Former $p = 0.049$; Adjusted Model 1 $\beta = -2.9\%$, $p = 0.065$ |
| **`NHANES 2007–2014`** (Veterans) | Crit-D Anhedonia+Mood (wt) | Active Mechanics **0.26** | Other Blue-Collar **0.40** · Former Mech **0.67** | Active vs. Former $p = 0.0053$ (`DPQ010` anhedonia $p = 0.0026$) |
| **`NHANES 2007–2014`** (Veterans) | Crit-E Sleep/Conc/Motor (wt) | Active Mechanics **0.85** | Other Blue-Collar **0.67** · White-Collar **0.68** | Dissociation anomaly: no commercial-work reduction in sleep/arousal |

---

## Section 3: Four Competing Mechanistic Hypotheses for Co-Scientist Tournament Debate

Feed these four rival hypotheses into Co-Scientist's Debate/Critique agents to force sharp, falsifiable experimental predictions rather than generic wellness rhetoric:

1. **Hypothesis H1 — Visuospatial–Motor Reconsolidation Interference (Criterion B Target):**  
   *Prediction:* Rebuilding/disassembling complex 3D mechanical assemblies (e.g., carburetor/small-engine/transmission sub-assemblies) shortly after brief trauma-cue activation or during high-intrusion evening windows will selectively reduce **intrusive flashback frequency (`PCL-5` Criterion B + daily EMA intrusion diaries)** more strongly than equally rewarding *verbal* diagnostic tasks or *aerobic* exercise, mediated by visuospatial working-memory load.
2. **Hypothesis H2 — Effort-Driven Reward Circuit Restoration (Criterion D Target — Strongly Aligned with NHANES Anhedonia Data):**  
   *Prediction:* Completing deterministic, bimanual mechanical repairs with unmistakable sensory-functional payoff (hearing a previously dead engine fire and idle smoothly) activates striatal–prefrontal effort-driven reward pathways, selectively easing **anhedonia, emotional numbing, and helplessness (`PCL-5` Criterion D & `PHQ-9 DPQ010`)** and shifting **DHEA/cortisol ratios** more strongly than repetitive non-outcome physical activity (e.g., treadmill walking). *Explains why protection vanishes in NHANES once former mechanics leave active wrenching.*
3. **Hypothesis H3 — Deterministic Causal Control vs. Commercial Shop Stressor Confounding (Explaining the NHANES Criterion-E Anomaly):**  
   *Prediction:* In commercial mechanic jobs (`NHANES Code 20`), flat-rate production deadlines, noise, shift fatigue, and musculoskeletal strain offset parasympathetic sleep/arousal benefits (`Criterion E = 0.85`). Removing commercial time pressure in a structured, self-paced therapeutic garage setting ("The Chuck Protocol") will unlock **parasympathetic recovery (nocturnal HRV, `ISI` insomnia score, `PCL-5` Criterion E)** alongside the Criterion-D anhedonia gains already visible in NHANES.
4. **Hypothesis H4 — Shoulder-to-Shoulder Engagement Bridge ("Trojan Horse" Against 36.5% Talk-Therapy Dropout):**  
   *Prediction:* Mechanical restoration workshops may produce their largest public-health impact not merely as monotherapy, but as a **high-retention (>80% completion) behavioral engagement bridge** that reduces avoidance (`Criterion C`), builds peer trust around a shared mechanical third-object, and doubles subsequent initiation and completion of gold-standard `PE`/`CPT`/`EMDR` among treatment-avoidant veterans.

---

## Section 4: Falsifiable Pilot Trial Design Constraints ("The Chuck Protocol")

Ask Google Co-Scientist to evolve an IRB-ready pilot protocol honoring these practical constraints:
- **Population:** U.S. military veterans with probable or clinician-confirmed PTSD (`PCL-5 ≥ 33`), stratified by prior trauma-therapy dropout or treatment reluctance.
- **Format & Cost:** 8-week structured small-engine / classic-automotive diagnostic & restoration workshop (2 sessions/week, 120 min/session; partnerable with community college auto bays, VA recreational therapy spaces, or veteran makerspaces—low capital cost, high scalability).
- **Recommended 3-Arm Dismantling Pilot (to isolate Chuck's craft from generic movement/socializing):**
  - **Arm A (Full Mechanical Diagnostics & Restoration — "Chuck Protocol"):** Structured fault-tree troubleshooting + 3D disassembly/precision repair + verifiable functional test in a 4–6 veteran shoulder-to-shoulder bay.
  - **Arm B (Active Physical / Repetitive Shop Control):** Equal hours, equal peer social time, equal physical exertion (e.g., gym/repetitive shop prep/cleaning) *without* deterministic troubleshooting or precision assembly.
  - **Arm C (Treatment-as-Usual / Standard VA Care Waitlist Bridge):** Captures baseline care retention and crossover feasibility.
- **Primary & Mechanistic Endpoints:**
  1. **Feasibility / Retention:** Session completion rate (target `≥ 80%`, benchmarking against the VA PTSD-Repository `63.5%` verbal trauma-therapy mean).
  2. **Clinical Efficacy:** Change in total `PCL-5` and **separate subscale deltas (Criteria B, C, D, E)** + `PHQ-9` (`DPQ010` anhedonia) + `WHODAS 2.0` functioning at Weeks 0, 4, 8, and 16.
  3. **Objective Mechanisms:** Daily smartphone EMA intrusion diary (`H1`), wearable nocturnal HRV & sleep efficiency (`H3`), pre/post salivary cortisol & DHEA (`H2`), and subsequent evidence-based psychotherapy uptake (`H4`).
