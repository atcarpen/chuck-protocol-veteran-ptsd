---
name: ingest-reference
description: "Convert raw PDFs or Markdown papers into RAG-ready corpus Markdown with YAML frontmatter, {#sec} anchors, and immediate SQLite Hybrid RAG indexing. Do not use for CSV/Parquet tables."
---
# Ingest Reference Pipeline (`/ingest-reference`)

Use this skill whenever adding scientific PDFs or structured literature digests into `reference/corpus/<domain>/` so `local-hybrid-rag` (`science_vault.db`) indexes them with clean structure and zero LLM indexing spend.

## Workflow Steps
1. **Verify Raw Drop Zone:** Confirm raw PDFs sit untouched in `reference/inbox_pdfs/` (read-only; never edit files inside `reference/inbox_pdfs/`).
2. **Run Black-Box Ingestion Script:** Inspect options with `--help` rather than loading script source into chat, then execute:
   ```powershell
   uv run --project tools/local_rag_mcp python .agents/skills/ingest-reference/scripts/ingest_document.py `
     --input "reference/inbox_pdfs/<file.pdf>" `
     --domain "chuck_honor" `
     --citation-key "Author2026Slug" `
     --title "Exact Paper Title" `
     --authors "Last, F.; Second, A." `
     --year 2026 `
     --doi "10.xxxx/xxxxx" `
     --tier "peer_reviewed" `
     --tags "ptsd,kinesthetic,veterans" `
     --entities "PCL-5,EMDR,HRV" `
     --reindex
   ```
   - Parser auto-routing: invokes `mineru` (math-heavy) or `docling` (table-heavy) if installed on `PATH`; otherwise runs layout-ordered `pymupdf` (`import pymupdf`) block and table extraction.
3. **Add Atomic Claims Summary:** Open the generated `reference/corpus/<domain>/YYYY_FirstAuthor_ShortSlug.md` and populate 2–5 verifiable `[anchor:<CitationKey>:c01]` bullets under `## Atomic Claims Summary {#sec-atomic-claims}` citing exact tables or figures.
4. **Verify Indexing:** Confirm the file appears in `science_vault.db`:
   ```powershell
   uv run --project tools/local_rag_mcp python tools/local_rag_mcp/cli.py stats
   ```
5. **Reference Schema:** Consult [frontmatter_schema.md](./references/frontmatter_schema.md) only when debugging metadata fields or parser routing.
