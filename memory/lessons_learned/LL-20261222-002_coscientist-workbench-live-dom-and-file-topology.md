---
doc_id: "LL-20261222-002"
citation_key: "LL-20261222-002"
title: "Co-Scientist Workbench Live URL, Markdown-Only Session Attachment Rule, and cosci/run-N Virtual File Topology"
date: "2026-12-22"
category: "browser_ui"
phase: "workbench_steering"
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"
exposure_count: 1
recurrence_count: 1
graduated_to: ".agents/rules/01-workbench-handoff.md"
superseded_by: ""
domain_tags: ["co-scientist-workbench", "browser-ui", "cosci", "provenance-beta", "labs-google-com"]
key_entities: ["labs.google.com/science/workbench/projects", "cosci/run-1", "ranking.html", "knowledge.md", "Provenance Beta", "Gemini 4 Neon"]
---
# Lesson: Co-Scientist Workbench Live URL, `.md` Attachment Rule & `cosci/run-<N>/` File Tree

## Causal Invariant {#sec-invariant}
`[LL-20261222-002]` ∵ `https://labs.google/science` is only the public Early Access marketing/waitlist page while the live authenticated Workbench lives at `https://labs.google.com/science/workbench/projects`, AND its `Hypothesis Generation` runner attaches `.md` briefings directly (not raw `.csv`/`.json`) while writing artifacts to a structured `cosci/run-<N>/` right-pane filesystem (`research-plan.md`, `knowledge.md`, `Literature_Index`, `ranking.html` in a `*.scf.usercontent.goog` iframe, `high-potential/`, `unscored/`, `non-viable/`, `abandoned/`, plus a `File` / `Provenance Beta` switcher) → ∴ Always target `https://labs.google.com/science/workbench/projects`, check `View background operations` before launching new compute, embed numeric CSV priors directly into `.md` outbound packets, and harvest inbound bundles from `cosci/run-<N>/` + `Provenance Beta`.

## Environment Check {#sec-env-check}
Verified directly via live read-only browser DOM inspection of `https://labs.google.com/science/workbench/projects` (active session `quirky-slate-owl`, `Standard run 4–6h`, `Gemini 4 Neon`, 11 built-in `/` workflows, `Settings > Usage` daily reset at midnight PT).

## Empirical Verification {#sec-verification}
Updated `.agents/rules/01-workbench-handoff.md`, `.agents/skills/workbench-handoff/SKILL.md`, `compile_steering_packet.py`, and `handoff_contracts.md` to encode the verified URL, `.md` briefing rule, and `cosci/run-<N>/` extraction mapping.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Already encoded into `.agents/rules/01-workbench-handoff.md` and `compile_steering_packet.py`.
