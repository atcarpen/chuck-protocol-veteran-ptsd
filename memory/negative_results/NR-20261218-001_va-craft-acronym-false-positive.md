---
doc_id: "NR-20261218-001"
citation_key: "NR-20261218-001"
title: "Exclude VA-CRAFT Acronym and MVA/VR Vehicle Trauma False Positives from Mechanical Craft RCT Counts"
date: "2026-12-18"
category: "acronym_and_keyword_trap"
evidence_tier: "internal_empirical"
kind: "negative_result"
status: "active"
domain_tags: ["clinicaltrials", "va-ptsd-repository", "va-craft", "false-positive", "mechanical-trade"]
key_entities: ["VA-CRAFT", "ClinicalTrials.gov", "VA PTSD-Repository", "ehlers2003", "sloan2012", "vantwoutfrank2024"]
---
# Negative Result: VA-CRAFT Acronym & Vehicle-Trauma False Positives

## Refutation Evidence {#sec-evidence}
Programmatic regex + manual inspection of `data/processed/va_ptsd_repository_arms_classified.csv` (`1,373` arms across `622` RCTs) and `data/processed/clinicaltrials_veteran_hands_on_pilots.csv` (`24` curated trials) established:
1. Searching `ClinicalTrials.gov` for `"craft"` surfaces `VA-CRAFT` (*Community Reinforcement and Family Training*), a family behavioral communication program with zero woodworking, metalworking, or mechanical craft component.
2. Searching VA `PTSD-Repository` arm descriptions for `"vehicle"` yields exactly `4` raw matches (`ehlers2003`, `sloan2012`, `vantwoutfrank2024`), all describing motor-vehicle-accident trauma exposure or VR warzone humvee driving exposure—not automotive restoration or mechanical troubleshooting.
3. True randomized clinical trial count for skilled mechanical/automotive/woodworking/trade training in veteran PTSD is verified as **`0` of `1,373` VA arms (`0.0%`)** and **`0` of `24` hands-on ClinicalTrials.gov pilots**.

## Outbound Exclusion Rule (DO NOT RE-EXPLORE) {#sec-exclusion}
- **Exclusion Rule:** Never cite `VA-CRAFT` trials or motor-vehicle-accident / VR humvee exposure studies (`ehlers2003`, `sloan2012`, `vantwoutfrank2024`) as prior RCTs of mechanical or craft-trade PTSD therapy; treat the skilled mechanical trade RCT evidence base strictly as `0 / 1,373` arms.
