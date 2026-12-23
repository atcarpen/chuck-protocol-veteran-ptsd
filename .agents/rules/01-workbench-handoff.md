---
trigger: model_decision
description: "Apply whenever preparing outbound steering prompts for Co-Scientist Workbench (labs.google/science), operating a Workbench browser session, or extracting tournament hypotheses, inline attributions, Literature Insights tables, and ERA code."
---
# Co-Scientist Workbench Bidirectional Handoff Protocol

## 1. Surface Awareness, Canonical URL & Verified Workbench UI
- **Canonical Authenticated URL:** `https://labs.google.com/science/workbench/projects` (project threads live at `/science/workbench/projects/<projectId>/threads/<threadId>`). Do NOT confuse this with `https://labs.google/science`, which is only the public marketing/Early Access waitlist page.
- **Verified Workbench Composer & Workflows:** Chat input supports `@` mentions and 11 built-in `/` workflows (`Hypothesis Generation`, `Literature Review`, `Deep Review`, `Computational Discovery`, `AlphaEvolve`, `Data Science Analysis`, `Dataset Search`, `Dynamic Visualization`, `LaTeX Manuscript`, `PDF Reader`, `Result Reproduction`), model selector (`Gemini 4 Neon` / `Gemini 4 Hydrogen`), background operations tracker pill, and `Settings > Usage` (resets daily at midnight PT).
- **Antigravity App (Personal Account, built-in browser):** Because Antigravity disallows nested `TypeName: "browser"` calls from custom subagents, the primary Front Desk coordinator stages files into `<Artifact Directory Path>/browser_sandbox/` and invokes the built-in `browser` subagent (`Model: "flash"`) directly (keeping DOM noise isolated in `browser`'s Flash window). If Google sign-in expires, pause and ask the user to sign in manually (`Browser: you took over`) and reply `"Signed in, continue"`. Never actuate `accounts.google.com`.
- **Antigravity IDE / CLI (`chrome-devtools-mcp`):** Operates over a single active local Google Chrome (`v144+`) remote-debugging connection (`chrome://inspect/#remote-debugging`, 60-second `Allow` window). Serialize all browser tasks through one persistent `workbench-operator`; never spawn parallel browser threads in IDE mode.
- **Human-Cadence Pacing & Compute Approval:** Space UI actions by `>= 5` seconds and poll long-running `Standard run (4–6h)` tournament or AlphaEvolve/ERA cycles every `30–60` seconds. Check background operations before submitting new runs so active compute is never duplicated or canceled; PAUSE for explicit user approval before triggering deep runs or file uploads.
- **Zero-Spend & Confidentiality Hygiene:** Strip all private, patient-identifiable, embargoed, or NDA-restricted terms before writing `@workbench_exports/outbound`. Never rely on paid external API keys.

## 2. Outbound Steering Packet Rules (Local Antigravity -> Workbench)
- Before drafting any prompt, query `local-hybrid-rag` (`search_negative_results` and `search_hybrid`) and consult `@memory/negative_results.md` plus `@memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md`.
- **Markdown-Only Session Context Rule:** While `uploads/` accepts `.csv`/`.json` files in a Workbench project, the Co-Scientist `Hypothesis Generation` runner attaches `.md` text briefings directly (not raw `.csv`/`.json`). Always compile pre-computed tabular priors directly into Markdown via `.agents/skills/workbench-handoff/scripts/compile_steering_packet.py` into `workbench_exports/outbound/YYYY-MM-DD_steer-<id>.md` (`<= 1,800` words) with four mandatory sections:
  1. **Calibrated Goal & Steerable Compute Directive** (scope + requested compute tier);
  2. **Empirical Outcome Deltas** (prior Hypothesis IDs paired with local statistical/code stdout results);
  3. **Hard Negative Constraints (`DO NOT RE-EXPLORE`)** pulled automatically from `@memory/negative_results.md` and `@memory/negative_results`;
  4. **Frozen Optimization & Evaluation Contract** anchored to an ADR in `@memory/decisions`.
- **Upload & Fill Guardrails:** Stage `<= 20` clean `.md` or `.csv` files (`<= 50 MiB` each, `<= 100 MiB` total). Never cram multi-thousand-word prompts into a single browser `fill` call (risk of truncation); prefer concise structured blocks or project `.md` uploads with explicit user confirmation.

## 3. Inbound Extraction & Quarantine Rules (Workbench -> Local Antigravity)
- **Verified Workbench Virtual File Tree (`Files` Right Pane):** Extract directly from `cosci/run-<N>/` and `logs/` rather than scraping chat prose:
  - `cosci/run-<N>/high-potential/` + `ranking.html` (rendered in a sandboxed `*.scf.usercontent.goog` iframe) -> `tournament_hypotheses.json`
  - `cosci/run-<N>/knowledge.md` + `Literature_Index` + `research-plan.md` + `View switcher` (`File` vs. `Provenance Beta`) + `logs/Project_literature` -> `provenance_ledger.json` & `traceable_report.md`
  - `cosci/run-<N>/non-viable/` & `abandoned/` -> candidate dead-branch leads for `memory/negative_results/`
- **Prevent 200K-Token Accessibility Snapshot Blowouts:** Call `take_snapshot` only on compact menus/controls. Never dump full-length reports via `take_snapshot`. Prefer native file opens/downloads or disk-first extraction.
- **Safe Export Extensions Only:** Save artifacts exclusively as `.md`, `.json`, `.csv`, `.pdf`, `.bib`, `.py`, or `.png` screenshots. Never download `.html`, `.svg`, `.xml`, `.sh`, or binary executables (blocked by Antigravity download rails).
- **Multi-Candidate Mechanism Capture (Elo Variance Defense):** Because small-match-count Elo deltas fluctuate across reruns, ALWAYS capture the **top 3–5 distinct mechanism-class hypotheses** (including Proximity cluster labels, Reflection critical flaws, pairwise debate summaries, and verbatim inline claim-citation spans), never solely Rank #1.
- **Atomic Run Bundle:** Land every run under `workbench_exports/runs/RUN-YYYYMMDD-HHMM/` containing:
  - `tournament_hypotheses.json`
  - `provenance_ledger.json`
  - `literature_matrix.csv` (when Literature Insights tables exist)
  - `era_candidates/` (quarantined code variations; never written directly to `scripts/` or `experiments/`)
  - `screenshots/` (visual provenance captures of Elo rankings and attribution cards)
- Validate every unpacked run with `.agents/skills/workbench-handoff/scripts/unpack_workbench_run.py` against `@reference/schemas/workbench_run_schema.json`, update `@local/state/active_run.md`, and immediately trigger `provenance-auditor` or `scripts/workflows/audit_tournament.py`.
