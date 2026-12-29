# Co-Scientist Workbench Handoff Contracts

## Authenticated Workbench Endpoint & Virtual Filesystem (`https://labs.google.com/science/workbench/projects`)
- **Project Uploads (`uploads/` vs. `.md` Session Context):** Project `uploads/` stores raw `.csv`/`.json` files, but Co-Scientist's `Hypothesis Generation` runner attaches `.md` briefings directly (e.g., `chuck_protocol/empirical_priors_briefing.md` or our compiled `steer-*.md`).
- **Live Run Artifact Tree (`cosci/run-<N>/` & `logs/`):**
  - `cosci/run-<N>/research-plan.md`, `knowledge.md`, `Literature_Index`, `logs/Project_literature` -> source context & `provenance_ledger.json`
  - `cosci/run-<N>/high-potential/` + `ranking.html` (sandboxed `*.scf.usercontent.goog` iframe) -> `tournament_hypotheses.json`
  - `cosci/run-<N>/unscored/`, `non-viable/`, `abandoned/` -> dead-branch & falsification candidates for `memory/negative_results/`
  - Right-pane `View switcher` toggles `File` vs. `Provenance Beta` for inline claim-to-source tracing.

## Outbound Steering Packet (`workbench_exports/outbound/YYYY-MM-DD_steer-<id>.md`)
- Word cap: `<= 1,800` words.
- Mandatory sections:
  1. Calibrated Goal & Steerable Compute Directive (`light-scan` | `deep-tournament` | `computational-discovery`)
  2. Empirical Outcome Deltas (prior Hypothesis IDs + local Python/DuckDB stdout numbers)
  3. Hard Negative Constraints (`DO NOT RE-EXPLORE` pulled from `memory/negative_results/`)
  4. Frozen Optimization & Evaluation Contract (pointing to active ADR in `memory/decisions/`)
  5. Staged Supporting Uploads (`<= 20` files, `<= 50 MiB` each, `<= 100 MiB` total)

## Inbound Quarantine Bundle (`workbench_exports/runs/RUN-YYYYMMDD-HHMM/`)
- `tournament_hypotheses.json`: Must capture top `3–5` distinct `mechanism_class` candidates with `hypothesis_id`, `title`, `rank`, `elo_score`, `proximity_cluster`, `reflection_critique`, and `proposed_test`.
- `provenance_ledger.json`: Maps each `claim_id` to `hypothesis_id`, `claim_text`, `source_citation` (DOI/PMID/URL), and verbatim `highlighted_span`.
- `literature_matrix.csv`: Tabular extraction queried exclusively via DuckDB SQL (`query_tabular_sql`).
- `era_candidates/`: Quarantined Python code variations evaluated via `era-sandbox-runner` (`Workspace: branch`).
- `audit_report.json`: Written exclusively by `provenance-auditor` or `scripts/workflows/audit_tournament.py` using 6-tier verdicts (`verified`, `contradicted`, `not_found`, `unsupported_leap`, `unverified_identifier`, `fabricated_citation`): passage-backed verdicts require verbatim `settling_passage` + `source_locus`, whereas `not_found` / `unverified_identifier` / `fabricated_citation` set `settling_passage: null` and require a versioned `search_record` (`fulltext_version`, `sections_checked`, `terms_checked`, `closest_passage`, `closest_passage_locus`).
- `AUDIT_VERDICTS_*.md`: Companion human-readable zero-trust audit ledger grouping `contradicted`, `not_found`, `unsupported_leap`, and `unverified_identifier` failures first, followed by `verified` claims with blockquoted verbatim passages and versioned search records.
