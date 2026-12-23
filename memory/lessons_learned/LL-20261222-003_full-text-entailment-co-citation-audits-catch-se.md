---
doc_id: LL-20261222-003
citation_key: LL-20261222-003
title: Full-Text Entailment & Co-Citation Audits Catch Semantic Inversions Behind
  HTTP-200 CrossRef DOIs
date: '2026-12-22'
category: provenance_audit
phase: inbound_verification
evidence_tier: internal_empirical
kind: lesson_learned
status: active
exposure_count: 2
recurrence_count: 2
graduated_to: ''
superseded_by: ''
domain_tags:
- provenance
- crossref
- full-text-audit
- co-citation
---
# Lesson: Full-Text Entailment & Co-Citation Audits Catch Semantic Inversions Behind HTTP-200 CrossRef DOIs

## Causal Invariant {#sec-invariant}
`[LL-20261222-003]` ∵ In RUN-20261222-02, 100% of cited DOIs in CLM-12 (Tekavec/Heo/Sun/Jo) and CLM-23 (Sabat 2025 PNAS) resolved CrossRef HTTP 200, yet PMC XML inspection revealed 0 sleep mentions in Tekavec, an inverted solvent direction in Sun (OR=1.69), and 0 reward/effort mentions in Sabat. → ∴ Never equate CrossRef HTTP 200 resolution with claim truth. Require Stage-2 PMC/full-text construct checks and >=2 independent lab/primary-table verification before promoting any Workbench claim into memory or manuscripts.

## Empirical Verification {#sec-verification}
workbench_exports/runs/RUN-20261222-02/audit_report.json (30 claims audited across 5 parallel pro agents: 17 verified, 1 unverified_id, 11 unsupported_leap, 1 fabricated_or_refuted).

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Promote via `/learn` on `exposure_count >= 2` into `.agents/hooks.json` (deterministic), `.agents/skills/` (procedural), or `.agents/rules/` (behavioral with rationale+outcome comment).
