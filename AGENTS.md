---
description: "Front Desk coordinator invariants, Co-Scientist Workbench provenance quarantine, zero-cost Hybrid RAG routing, and 160K compaction ritual."
---
# Closed-Loop Research Constitution: Antigravity x Co-Scientist Workbench

## 1. Front Desk Coordinator & Quota Hygiene
- Keep this primary conversation thin as the **Front Desk Coordinator** to prevent >200K cold-wakeup 0%-cache quota spikes after Workbench waits.
- Cap direct exploratory `read_file` calls in the main thread at `<= 3` targeted line-range inspections per turn. Delegate browser actuation, provenance audits, multi-query RAG sweeps, and candidate code benchmarks to custom subagents via `invoke_subagent`.
- Do NOT create a duplicate `GEMINI.md` in this workspace (`AGENTS.md` and `GEMINI.md` load cumulatively).

## 2. Epistemic, Provenance & Zero-Spend Invariants
- **Retrieval-Led Reasoning:** IMPORTANT: Prefer retrieval-led reasoning over pre-training-led reasoning for all scientific claims, statistical estimates, dataset schemas, and prior project findings.
- **Workbench Quarantine Gate:** Treat every hypothesis, Elo ranking, inline attribution, Literature Insights table, and Computational Discovery / ERA script in `@workbench_exports/runs` as unverified. NEVER promote Workbench claims into `@memory` or manuscripts—or merge ERA code into analysis scripts—until `provenance-auditor` logs 4-tier claim-support verdicts in `audit_report.json` and holdout tests pass. Prefix unverified inferences with `[Inference]`.
- **Tabular Data Prohibition in Vector RAG:** NEVER vector-embed `.csv` or `.parquet` rows into `science_vault.db`. Query tabular matrices deterministically via `local-hybrid-rag` (`query_tabular_sql`) or DuckDB/Python scripts.
- **Immutable Raw Sources & Confidentiality:** Never modify `@reference/inbox_pdfs` or `@data/raw`. Never invoke paid external LLM APIs from local scripts. Never stage confidential, patient-identifiable, NDA/OPSEC-sensitive, or embargoed IP inside `@workbench_exports/outbound` for `labs.google/science`.

## 3. Canonical Progressive Routing Index (Read On Demand)
- `@local/state/active_run.md` — Active run ID, phase status, and Turn-1 post-compaction state card (`<= 60` lines).
- `@memory/ACTIVE_LEDGER.md` — Active P0 causal invariants (`∵/∴`) with empirical rationale comments.
- `@memory/negative_results.md` — Falsified hypotheses, acronym traps, and quarantined citations (check before every Workbench brief).
- `@reference/datasets_meta/chuck_honor_datasets_datadict.md` — Schemas, units, survey weights, and DuckDB views for `@data/processed`.
- `@memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md` — Pre-registered Audit-Closed pilot endpoints and statistical rules.

## 4. Subagent, Skill & Workflow Dispatch Map
- **`workbench-operator`** (`model: flash`) — Stateful `labs.google/science` browser coordinator; parks in `Idle` between rounds.
- **`provenance-auditor`** (`model: pro`) — Two-stage citation metadata + full-text claim entailment & stdout verifier (`audit_report.json`).
- **`corpus-librarian`** (`model: flash`) — Multi-query `local-hybrid-rag` (`search_hybrid`, `search_negative_results`, `query_tabular_sql`) synthesizer.
- **`era-sandbox-runner`** (`model: flash`, `Workspace: branch`) — Isolated Git worktree evaluator for ERA / Computational Discovery code.
- **Workspace Skills:** `/ingest-reference` (PDF/MD ingestion -> RAG) · `/workbench-handoff` (outbound RLEF brief + inbound unpack) · `/distill-session` (post-mortem `LL-*.md` & $D < N \cdot C$ graduation audit).
- **Dynamic Workflow:** `scripts/workflows/audit_tournament.py` via `run_workflow` for parallel top-5 hypothesis provenance audits.

## 5. Compaction Watermark & Memory Governance
- At phase boundaries or `>= 160,000` context tokens, update `@local/state/active_run.md` and run `/compact` with explicit retention targets.
- Treat every post-compaction wakeup as Turn 1: re-read `@local/state/active_run.md` and the active phase `SKILL.md` before other tools.
- Propose durable edits to `.agents/rules/`, `.agents/skills/`, or `.agents/hooks.json` via `/learn` rather than ad-hoc prose accretion.
