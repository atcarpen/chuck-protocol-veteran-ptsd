---
doc_id: LL-20261223-001
citation_key: LL-20261223-001
title: 'PsyArXiv Pre-Moderation Gate: Early IRB/ERB Dockets, Scholar Contact Email,
  Pure Empirical Genre Separation, and Dataset Reference DOIs'
date: '2026-12-23'
category: publication_governance
phase: manuscript_release
evidence_tier: internal_empirical
kind: lesson_learned
status: active
exposure_count: 1
recurrence_count: 1
graduated_to: ''
superseded_by: ''
domain_tags:
- psyarxiv
- irb
- preprint
- open-science
---
# Lesson: PsyArXiv Pre-Moderation Gate: Early IRB/ERB Dockets, Scholar Contact Email, Pure Empirical Genre Separation, and Dataset Reference DOIs

## Causal Invariant {#sec-invariant}
`[LL-20261223-001]` ∵ On 2026-12-23, PsyArXiv rejected Version 1 of The Chuck Protocol citing institutional IRB oversight for public federal secondary data, banning hybrid empirical + pilot-protocol papers, and discouraging AI-produced manuscript text even when backed by multi-gate provenance verification (`audit_report.json` + 100% live CrossRef DOIs + deterministic local Python pipelines). → ∴ **Permanent Venue Routing Policy:** Do NOT target PsyArXiv (or other gatekept preprint venues that reject transparent, multi-gate-verified AI-assisted/produced research or require university IRB dockets for public federal secondary data) unless explicitly overridden by the user. Publish directly via **CERN Zenodo** (permanent DataCite DOI auto-minted from `.zenodo.json` + GitHub Release), **GitHub** (`CITATION.cff`), **ORCID**, and **OSF**, gated by `scripts/lint_open_science_readiness.py` and optional 8-principle CARE compliance reports (`scripts/generate_care_checklist.py`).

## Empirical Verification {#sec-verification}
Verified against live https://www.psyarxiv.org/about/policies (Dec 2, 2026), Knoechel et al. (2024) CARE PDF (`ref-2024-knoechel-care-responsible-ai`), PNAS Generative AI Policy, and live Zenodo DOI `10.5281/zenodo.25578259`; encoded into `.agents/rules/04-milestone-audit-rubric.md` (Item 6), `scripts/lint_open_science_readiness.py`, and `scripts/generate_care_checklist.py`.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Promote via `/learn` on `exposure_count >= 2` into `.agents/hooks.json` (deterministic), `.agents/skills/` (procedural), or `.agents/rules/` (behavioral with rationale+outcome comment).
