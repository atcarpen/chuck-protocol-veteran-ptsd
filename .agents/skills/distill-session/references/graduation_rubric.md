# Anti-Rot Memory Graduation Rubric ($D < N \cdot C$)

## 4-Tier Memory Lifecycle
- **Tier 0 (`local/memory/journal/YYYY-MM-DD.jsonl`):** Zero-token automatic `Stop` hook telemetry.
- **Tier 1 (`memory/lessons_learned/`, `memory/negative_results/`, `memory/decisions/`):** Indexed in `local-hybrid-rag`; 0 startup prompt tokens.
- **Tier 2 (`.agents/rules/*.md` & `.agents/skills/*/SKILL.md`):** Progressive-disclosure constraints and reusable procedures.
- **Tier 3 (`AGENTS.md` <= 4.5 KB + `.agents/hooks.json`):** Pinned universal invariants and zero-token deterministic gates.

## Promotion Triage (Preventing Lint Leakage, Skill Leakage & False Scar Accretion)
1. **Verify Environment First:** Never promote a transient outage or bad OCR parse into a rule (prevents False Scar Accretion).
2. **Apply the $D < N \cdot C$ Crossover Law:** Where $D$ = one-time script cost, $N$ = expected future occurrences, $C$ = repeat error/token cost:
   - **Deterministic check (paths, schemas, byte caps, regexes):** Graduate to `.agents/hooks.json` (0 prompt tokens), then archive the lesson card to `memory/archive/graduated_scars/` (`status: graduated`).
   - **Multi-step procedure:** Update an existing `.agents/skills/<name>/SKILL.md` via `/learn` (avoid over-tuning after narrow single-dataset anomalies).
   - **Behavioral scientific constraint (`exposure_count >= 2`):** Add a single causal `∵/∴` rule to `memory/ACTIVE_LEDGER.md` or `.agents/rules/*.md` with a compact `<!-- rationale: <empirical outcome> -->` HTML comment (cuts excess prompt growth by 99.3%).
3. **10-Session Hygiene Ritual:** Retire obsolete notes to `memory/archive/dormant_scars/` (`status: dormant`) so `local-hybrid-rag` (`status = 'active'`) stays crisp.
