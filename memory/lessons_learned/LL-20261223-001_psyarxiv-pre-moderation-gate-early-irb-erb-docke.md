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
`[LL-20261223-001]` ∵ On 2026-12-23, PsyArXiv rejected Version 1 of The Chuck Protocol citing missing IRB oversight evidence for secondary data, incomplete empirical/protocol structure, and Dec 2 2026 policy requirements (Title Page contact email, ban on standalone protocols/study plans, and References-list DOIs for datasets and code). → ∴ Before any future PsyArXiv submission, run scripts/lint_psyarxiv_readiness.py and pass all 6 checks: (1) dedicated early Ethics & IRB Oversight section naming originating institutional IRB/ERB protocol numbers (e.g. CDC NCHS ERB #2005-06 & #2011-17) or institutional/independent IRB determination, (2) pure APA 7th empirical research report separated from prospective trial protocols/study plans (archived on OSF Registrations/Zenodo instead) unless formatted as Stage 1 Registered Report, (3) dedicated public scholar contact email alias on Title Page, (4) formal APA dataset and software DOI entries inside References, (5) CRediT and Responsible AI (psyarxiv.org/preprint/g3m5f) disclosure, and (6) exact manuscript-to-metadata parity. Never resubmit a rejected manuscript without addressing every moderator point.

## Empirical Verification {#sec-verification}
Verified verbatim against live https://www.psyarxiv.org/about/policies (updated Dec 2, 2026) and rejection record 44fcf37b-f3b2-48ea-a602-9ba15e401673; encoded into .agents/rules/04-milestone-audit-rubric.md (Item 6) and scripts/lint_psyarxiv_readiness.py.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Promote via `/learn` on `exposure_count >= 2` into `.agents/hooks.json` (deterministic), `.agents/skills/` (procedural), or `.agents/rules/` (behavioral with rationale+outcome comment).
