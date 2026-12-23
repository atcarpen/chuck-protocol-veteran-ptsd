---
trigger: glob
globs: "**/*.py, **/*.csv, **/*.parquet, **/*.sql"
description: "Statistical rigor, reproducibility, DuckDB tabular hygiene, and stdout metric logging for all Python, SQL, CSV, and Parquet work."
---
# Scientific Code & Tabular Data QC Rules

## 1. Reproducibility & Environment Hygiene
- Set explicit deterministic random seeds (`seed = 42` or ADR-specified seed) for all simulations, bootstraps, permutation tests, and train/test splits.
- Run local analytical and RAG scripts through `uv run --project tools/local_rag_mcp` or the local Python environment with zero external paid LLM API calls.
- Never load raw `.csv` files (`> 200` rows) verbatim into chat context; inspect column metadata in `@reference/datasets_meta` and compute summaries via DuckDB SQL (`query_tabular_sql`) or parameterized Python scripts.

## 2. Statistical & Epistemic Controls
- **Survey & Subgroup Integrity (`NHANES` / `VA PTSD-Repository`):** Report both unweighted `n` and survey-weighted estimates (using `wt8yr = WTMEC2YR / 4.0` for pooled 2007–2014 NHANES waves), HC3 heteroskedasticity-robust standard errors for regressions, and exact control denominators (never drop missingness silently).
- **Multiple-Testing & Pre-Registration:** Apply Benjamini-Hochberg FDR adjustment across exploratory multi-endpoint sweeps and never tune scoring criteria after inspecting holdout results; check `@memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md` first.
- **Known Data-Hygiene Invariants:** Zero out SAS XPORT IBM float-zero artifacts (`~5.397e-79`), strip NHANES `DPQ` refused/don't-know codes (`7`, `9`) before scoring (`max(PHQ-9) = 27`), honor the `DPQ100` skip pattern (`PHQ-9 = 0 -> DPQ100 = 0`), and exclude `VA-CRAFT` family-training acronym false positives in ClinicalTrials.gov scans.

## 3. Code-to-Claim Stdout Auditability
- Every experimental script under `experiments/` or `scripts/` must emit a structured JSON summary (`results.json` + concise stdout block) logging sample sizes, exact effect sizes, 95% CIs, p-values, and input dataset SHA-256 hashes so `provenance-auditor` can cross-check every reported number against execution logs.
- Test Computational Discovery / ERA candidate scripts inside an isolated Git worktree (`era-sandbox-runner` with `Workspace: branch`) before touching production analysis files.
