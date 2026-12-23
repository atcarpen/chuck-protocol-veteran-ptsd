---
name: distill-session
description: "Record atomic post-mortem lessons and negative results, evaluate D < N*C graduation candidates for /learn, and archive superseded scars. Do not use for browser runs or PDF parsing."
---
# End-of-Session Memory Distillation & Anti-Rot Audit (`/distill-session`)

Run this skill before closing a research session or every 10 runs to compound institutional memory without bloating `AGENTS.md`.

## Workflow Steps
1. **Inspect Current Memory State:**
   ```powershell
   python .agents/skills/distill-session/scripts/curate_memory.py status
   ```
2. **Capture New Post-Mortem Lesson (`LL-YYYYMMDD-NNN`) or Falsified Result (`NR-YYYYMMDD-NNN`):**
   ```powershell
   python .agents/skills/distill-session/scripts/curate_memory.py add-lesson `
     --title "Concise lesson title" `
     --category "statistical_method" `
     --phase "empirical_modeling" `
     --trigger "Observed empirical trigger" `
     --constraint "Actionable operational constraint" `
     --verification "Empirical verification proof" `
     --tags "nhanes,ptsd"
   ```
   ```powershell
   python .agents/skills/distill-session/scripts/curate_memory.py add-negative `
     --title "Refuted hypothesis or citation trap" `
     --category "falsified_hypothesis" `
     --evidence "Exact stdout or primary-source refutation" `
     --directive "DO NOT RE-EXPLORE constraint for outbound briefs" `
     --tags "ptsd,trials"
   ```
3. **Run Anti-Rot & Graduation Audit ($D < N \cdot C$):**
   ```powershell
   python .agents/skills/distill-session/scripts/curate_memory.py audit
   ```
   - Lessons with `exposure_count >= 2` are surfaced for `/learn` promotion into `.agents/hooks.json` (deterministic check, 0 tokens), existing `.agents/skills/*/SKILL.md` (procedural), or `.agents/rules/*.md` (behavioral with rationale+outcome comment).
   - Move retired or graduated cards cleanly via `audit --archive-id <doc_id> --target graduated|dormant`.
4. **Refresh Hybrid RAG & Pair with `/learn`:** Reindex `science_vault.db` if needed and invoke `/learn` to review any proposed `.agents/` diff before closing. See [graduation_rubric.md](./references/graduation_rubric.md) for triage thresholds.
