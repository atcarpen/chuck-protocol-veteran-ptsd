---
doc_id: "ref-2026-blueprint-antigravity-coscientist"
citation_key: "AntigravityCoScientistBlueprint2026"
title: "Synthesized Deep Research Blueprint: Closed-Loop Google Antigravity x Co-Scientist Workbench Architecture, Zero-Cost Hybrid RAG, and Compounding Memory"
authors: ["Deep Research Study 1", "Deep Research Study 2"]
year: 2026
venue: "Gemini Deep Research Synthesis (Verified Against Antigravity Official Docs)"
doi: ""
pmid: ""
evidence_tier: "internal_empirical"
kind: "reference"
status: "active"
domain_tags: ["antigravity", "co-scientist-workbench", "hybrid-rag", "context-engineering", "compounding-memory"]
key_entities: ["AGENTS.md", "SQLite FTS5", "sqlite-vec", "FastEmbed", "DuckDB", "Chroma Context Rot", "NoLiMa", "Citation Checker", "Dataset Curator", "hooks.json"]
parser_pipeline: "markdown-normalizer"
source_sha256: "deep-research-2026-12-22"
ingested_at: "2026-12-22"
---
# Synthesized Deep Research Blueprint: Antigravity x Co-Scientist Workbench

## Atomic Claims Summary {#sec-atomic-claims}
- [anchor:Blueprint2026:c01] Across a modeled 15-turn analysis session, replacing native full-corpus loading (`234,000 + 15C` tokens) with bounded 6-chunk local Hybrid RAG (`~256,200` tokens total) saves `3.0x` subscription quota at `35,000` corpus tokens, `5.6x` at `80,000`, and `12.6x` at `200,000`.
- [anchor:Blueprint2026:c02] In the `agy-hq` telemetry audit (`68` sessions, `4,894` steps, `505.8M` gross tokens), active subagents stepping every `3–8s` inside the ~5-minute prefix-cache TTL achieved `97.4%–97.9%` cache hits, whereas waking an idle `207K`-token main thread incurred a `0%` cache hit (`414K` uncached tokens in 2 turns); compacting at `160,000` tokens slashed cold-wakeup uncached spend by `89.2%` (`252,166 -> 27,244` tokens).
- [anchor:Blueprint2026:c03] Context Rot (Chroma, Jul 2025) and NoLiMa (Feb 2025: 11/13 models <50% baseline at `32K` tokens without lexical overlap) show coherent same-domain distractors degrade long-context reasoning, whereas EMNLP 2026 EBG showed focal full-context reading beats narrow 256-token chunks by `+13–36pp` below `~35K` tokens—justifying a hybrid threshold (`<35K` targeted `read_file` vs. `>=35K` Hybrid RAG capped at `6–8` reranked chunks).
- [anchor:Blueprint2026:c04] IntuitionLabs (Sep 2026) found deep-research agents maintain `>94%` valid URLs yet only `39%–77%` factual claim-support accuracy, while cross-checking numerical claims against execution stdout cut fabricated key results from `46%` to `4%`. DeepMind Science Skills Citation Checker reached `90.2%` metadata precision (`Gemini 4 Argon`) and `95.1%` entailment precision / `86.0%` accuracy (`Gemini 4 Carbon`). Every verdict in `audit_report.json` therefore enforces a 6-tier split (`verified`, `contradicted`, `not_found`, `unsupported_leap`, `unverified_identifier`, `fabricated_citation`): passage-backed verdicts carry a verbatim primary-source `settling_passage` + `source_locus`, whereas `not_found` / `unverified_identifier` / `fabricated_citation` set `settling_passage: null` and attach a versioned `search_record` (`fulltext_version`, `sections_checked`, `terms_checked`, `closest_passage`, `closest_passage_locus`) so third parties can repeat every check without trusting the auditor.
- [anchor:Blueprint2026:c05] Vercel (Jan 2026) measured a `56%` passive skill non-invocation rate (`53%` pass rate) lifted to `79%` by retrieval-first directives and `100%` by a compact `<=8 KB` `AGENTS.md` routing index. Chakrabarti (Aug 2026, `247,694` instruction lifetimes across `1,867` repos) found uncommented prompt files grow `+226%` (`-24.1pp` adherence under 16 noisy rules) and wholesale rewrites rebound to `91.5%` within 10 commits, whereas empirical rationale+outcome comments eliminate `99.3%` of excess growth.

## Pillar A: Browser-in-the-Loop Orchestration & Elo Variance {#sec-pillar-a}
- Antigravity App (`v2.30.0+`, personal accounts) provides an isolated built-in side-panel browser; Antigravity IDE (`v2.6.0+`) attaches via `chrome-devtools-mcp` to a single running local Chrome (`v144+`) instance (`chrome://inspect/#remote-debugging`).
- Prevent `200K`-token `take_snapshot` spikes (`427,400` chars documented on `chrome-devtools-mcp v1.11.0`) by using native downloads or `evaluate_script` with `filePath`, and never rely on blocked download extensions (`.html`, `.svg`, `.xml`, `.sh`).
- Because small-match Elo tournaments fluctuate across reruns (`Kaimen-Inc/Co-Scientist`), always capture the top `3–5` distinct mechanism-class hypotheses plus Proximity clusters and Reflection critiques.

## Pillar B: Local Hybrid RAG & Dual 20K Token Budgets {#sec-pillar-b}
- Stack: SQLite FTS5 BM25 (safe double-quoted token OR queries) + FastEmbed ONNX (`BAAI/bge-small-en-v1.5`, 384 dims) + `sqlite-vec`/NumPy cosine + adaptive RRF ($k=60$) + ONNX Cross-Encoder (`Xenova/ms-marco-MiniLM-L-6-v2`) + MMR deduplication (`top_k <= 8`). Tabular CSV/Parquet files MUST be queried via DuckDB SQL, never vector-embedded.
- Antigravity limits: `24,000`-byte per-file rule truncation (after `@[label](path)` expansion), flat 1-level scan in `.agents/rules/` and `.agents/agents/`, strict `snake_case` rule triggers, dual `20,000`-token budgets (Rules vs. Customizations), and valid mapped tool names in `.agents/agents/*.md` to avoid subagent process hangs.

## Pillar C: Four-Tier Memory & D < N*C Graduation Law {#sec-pillar-c}
- Tier 0: zero-token `Stop` JSONL journal (`local/memory/journal/`). Tier 1: RAG-indexed `memory/lessons_learned/`, `memory/negative_results/`, `memory/decisions/`. Tier 2: `.agents/rules/` and `.agents/skills/`. Tier 3: pinned `AGENTS.md` (`<=4.5 KB`) + zero-token `.agents/hooks.json`.
- English prose guardrails still fail `9.87%` of the time against post-trained reflexes. Graduate recurring (`exposure_count >= 2`) deterministic checks to `.agents/hooks.json` whenever $D < N \cdot C$, archiving absorbed cards to `memory/archive/graduated_scars/`.
