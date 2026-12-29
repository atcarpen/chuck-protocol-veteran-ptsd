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

## 3. Six-Tier Claim-Support Verdict Rubric (`audit_report.json`)
Classify every `claim_id` in `provenance_ledger.json` into exactly one verdict conforming to `reference/schemas/workbench_run_schema.json`:
1. `verified`: Identifier resolves and retrieved primary full text, table, or local empirical stdout directly entails the claimed direction, magnitude, and population (`settling_passage` required).
2. `contradicted`: Cited primary source resolves and directly refutes or reverses the claimed direction, ranking, dosage, or presence (`settling_passage` required; append immediately to `@memory/negative_results.md`).
3. `not_found`: Cited paper resolves, but the claimed statistic, outcome, or mechanism never appears in the checked text (including wrong-paper misattributions and protocol-only citations). `settling_passage` MUST be `null`; backed strictly by a versioned `search_record`. Quarantine from synthesis.
4. `unsupported_leap`: Cited paper resolves and reports an adjacent finding (`settling_passage` required), but the claim extrapolates illegitimately across species, clinical populations, or non-causal designs (including single-lab co-citations). Quarantine from synthesis.
5. `unverified_identifier`: Citation string is unpinned (`[Ref N]` without DOI/PMID/author) or returns CrossRef HTTP 404 without a verified primary identifier (`settling_passage: null`; `search_record` required).
6. `fabricated_citation`: Non-existent bibliographic reference absent from CrossRef, PubMed, OpenAlex, and publisher indexes (`settling_passage: null`; `search_record` required; log immediately in `@memory/negative_results.md`).

### Zero-Trust Verbatim Passage vs. Versioned Search Record Invariant
A resolving DOI only proves a paper exists, and an auditor summary still asks readers to trust the auditor. Every verdict in `audit_report.json` (and companion `AUDIT_VERDICTS_*.md`) MUST enforce:
- **Passage-Backed Verdicts (`verified`, `contradicted`, `unsupported_leap`):** Non-empty verbatim primary-source **`settling_passage`** (exact character-for-character substring, never paraphrased) + exact **`source_locus`** (DOI/PMID/PMCID + section/table/key), with optional `search_record`.
- **Search-Backed Verdicts (`not_found`, `unverified_identifier`, `fabricated_citation`):** **`settling_passage: null`** (never fabricate or force a pseudo-settling quote when the paper never makes the point) paired with a mandatory **`search_record`** logging: `source_id`, **`fulltext_version`** (exact VoR/preprint/abstract version & retrieval date/length), **`sections_checked`**, **`terms_checked`** (exact query strings -> hit counts), and **`closest_passage`** + **`closest_passage_locus`** found verbatim in the cited source.
