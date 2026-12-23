---
doc_id: "LL-YYYYMMDD-NNN"
citation_key: "LL-YYYYMMDD-NNN"
title: "<Concise lesson title>"
date: "YYYY-MM-DD"
category: "statistical_method" # hypothesis_steering | rag_pipeline | browser_ui | statistical_method | code_bug | tool_quirk
phase: "empirical_modeling"    # scoping | workbench_steering | provenance_audit | empirical_modeling | curation
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"               # active | dormant | graduated | superseded
exposure_count: 1
recurrence_count: 1
graduated_to: ""
superseded_by: ""
domain_tags: ["research-ops"]
---
# Lesson: <Concise lesson title>

## Causal Invariant {#sec-invariant}
`[LL-YYYYMMDD-NNN]` ∵ <observed empirical trigger> → ∴ <actionable operational constraint>

## Environment Check (Preventing False Scar Accretion) {#sec-env-check}
- Verify failure was not caused by transient network outage, broken OCR, or local typo.

## Empirical Verification {#sec-verification}
- Exact stdout test or rerun proving the fix works.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- At `exposure_count >= 2`, evaluate deterministic hook vs. existing skill vs. rationale-annotated rule via `/learn`.
