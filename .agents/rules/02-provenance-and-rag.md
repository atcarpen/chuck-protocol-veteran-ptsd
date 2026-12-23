---
trigger: model_decision
description: "Apply whenever searching local reference papers or memory cards, querying CSV/Parquet datasets, ingesting PDFs, or auditing Co-Scientist Workbench citations, literature tables, and numerical claims."
---
# Local Hybrid RAG & Scientific Provenance Verification Protocol

## 1. Three-Tier Retrieval Routing Hierarchy
1. **Immediate Focal Pool (`< 35,000` tokens / `1–4` full papers or `<= 15` digests):** Use targeted `read_file(Path, StartLine, EndLine)` or `local-hybrid-rag` `get_section_lines` targeting `{#sec-...}` / `{#claim-...}` anchors to preserve full multi-hop reasoning without dumping >800-line files.
2. **Full Reference Corpus & Episodic Memory (`>= 35,000` tokens or cross-session recall):** Call `local-hybrid-rag` (`search_hybrid`) with `top_k: 6` (hard cap `<= 8`) and `status: "active"`. Always call `search_negative_results` before finalizing new hypotheses or Workbench prompts. Never inject `> 8` chunks per query (prevents coherent-filler Context Rot).
3. **Tabular Matrices (`@data/processed/*.csv`, `@reference/datasets/*.parquet`, `literature_matrix.csv`):** NEVER embed or chunk raw rows into vector search. Inspect `@reference/datasets_meta/chuck_honor_datasets_datadict.md` and run deterministic read-only SQL via `local-hybrid-rag` (`query_tabular_sql`) or DuckDB/Python scripts. Verify row counts and null fractions before citing aggregates.

## 2. Two-Stage Provenance Verification Gate
Deep-research agents exhibit >94% valid URLs yet only 39%–77% factual claim-support accuracy. Every inbound Workbench run in `@workbench_exports/runs/` MUST pass a two-stage audit before entering `@memory/` or manuscripts:
- **Stage 1 — Bibliographic & Identifier Validation:** Verify DOIs, PMIDs, NCT IDs, authors, and venues using installed `scientific-literature` skills (`citation-checker`, `literature-search-openalex`, `pubmed-database`, `clinical-trials-database`) and CrossRef/OpenAlex metadata.
- **Stage 2 — Full-Text Entailment & Quantitative Table Audit:**
  - Pull authorized open-access full texts via `paper-finder` into `@reference/inbox_pdfs` (flag paywalled `no full text` papers for manual user drop), convert offline via `/ingest-reference`, and check logical entailment of direction, magnitude, population, and control group.
  - Audit quantitative Literature Insights rows via `dataset-curator` / `citation-check-viewer` and verify computed numbers against local execution stdout logs.
  - **Co-Citation Independence Check:** Whenever a quantitative threshold underpins a top-5 hypothesis, verify `>= 2` independent primary empirical tables rather than habitual co-citations repeating one earlier study's introduction.

## 3. Four-Tier Claim-Support Verdict Rubric (`audit_report.json`)
Classify every `claim_id` in `provenance_ledger.json` into exactly one verdict:
1. `verified`: Identifier resolves, full text or primary table directly entails the claimed direction/magnitude/population, and any local numeric figure matches stdout logs.
2. `unverified_identifier`: Publisher/preprint page resolves legitimately, but DOI returns HTTP 404 on CrossRef (e.g., DataCite or brand-new preprint). Permitted only with explicit `[Unverified Preprint]` tag.
3. `unsupported_leap`: Cited paper is real, but its text does not substantiate the specific claim, population, or mechanism attached to it (including habitual co-citations). Quarantine from synthesis.
4. `fabricated_or_refuted`: Non-existent citation or contradicted by primary full text / local empirical stdout. Append immediately to `@memory/negative_results.md` and `@memory/negative_results/`.
