---
name: workbench-handoff
description: "Compile sanitized outbound Co-Scientist Workbench steering briefs with negative-result blocks and unpack/validate inbound run bundles. Do not use for PDF ingestion or memory archiving."
---
# Co-Scientist Workbench Bidirectional Handoff (`/workbench-handoff`)

Use this skill at both ends of a Google Labs Co-Scientist Workbench (`https://labs.google.com/science/workbench/projects`) compute cycle.

## Outbound Phase (Local Antigravity -> Co-Scientist Workbench)
1. **Query Prior Memory:** Ensure `local-hybrid-rag` (`search_negative_results` + `search_hybrid`) has surfaced overlapping dead ends and local findings.
2. **Compile Outbound Steering Packet (`<= 1,800` words, `.md` briefing required by Co-Scientist runner):**
   ```powershell
   python .agents/skills/workbench-handoff/scripts/compile_steering_packet.py `
     --steer-id "001_chuck-protocol" `
     --goal-file "Google_Co_Scientist_Seed_Packet.md" `
     --adr "memory/decisions/ADR-001_chuck_protocol_evaluation_contract.md" `
     --compute-tier "deep-tournament" `
     --stage-files "data/processed/onet_22_occupations_mechanic_skill_signature.csv,data/processed/nhanes_veterans_by_occupation_summary.csv,data/processed/va_ptsd_repository_modality_summary.csv,data/processed/clinicaltrials_veteran_hands_on_pilots.csv"
   ```
   - Automatically injects active `DO NOT RE-EXPLORE` negative results, checks upload caps (`<= 20` files, `<= 50 MiB` each), and fails closed if confidentiality/OPSEC terms appear.
3. **Human Review & Browser Delegation:** Check the live Workbench `View background operations` tracker first so active `cosci/run-<N>/` compute is never interrupted. Present the compiled `workbench_exports/outbound/YYYY-MM-DD_steer-<id>.md` for user approval, then invoke the built-in `browser` subagent (`Model: "flash"`, App mode) or `workbench-operator` (IDE mode).

## Inbound Phase (Co-Scientist Workbench -> Local Antigravity)
1. **Extract from Workbench `Files` Tree (`cosci/run-<N>/`):**
   - Map `cosci/run-<N>/high-potential/` + `ranking.html` -> `tournament_hypotheses.json`, `knowledge.md` + `Literature_Index` + `Provenance Beta` + `research-plan.md` -> `provenance_ledger.json` & `traceable_report.md`, and inspect `non-viable/` + `abandoned/` for candidate negative results.
2. **Initialize or Validate Run Bundle:**
   ```powershell
   python .agents/skills/workbench-handoff/scripts/unpack_workbench_run.py --run-id "RUN-20261222-01" --validate
   ```
   - Validates `tournament_hypotheses.json`, `provenance_ledger.json`, and `audit_report.json` against `reference/schemas/workbench_run_schema.json` and refreshes `local/state/active_run.md`.
2. **Mandatory Provenance Gate:** Immediately invoke `provenance-auditor` or run `scripts/workflows/audit_tournament.py` via `run_workflow` before promoting any claim to `memory/`.
3. **Contracts Reference:** Read [handoff_contracts.md](./references/handoff_contracts.md) only when inspecting JSON schema field expectations.
