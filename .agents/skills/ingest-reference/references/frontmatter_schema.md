# Canonical Reference Frontmatter & Parser Routing Reference

## Required YAML Frontmatter Fields (`reference/corpus/<domain>/YYYY_FirstAuthor_ShortSlug.md`)
- `doc_id`: Unique kebab-case identifier (`ref-YYYY-firstauthor-slug`)
- `citation_key`: Short alphanumeric key (`Carpenter2026ChuckHonor`)
- `title`, `authors` (list), `year` (int), `venue`, `doi`, `pmid`
- `evidence_tier`: `peer_reviewed` | `preprint` | `workbench_verified` | `internal_empirical`
- `kind`: `reference` | `dataset_meta` | `lesson_learned` | `negative_result` | `adr`
- `status`: `active` | `superseded` | `retracted`
- `domain_tags`: List of lowercase hyphenated topic tags
- `key_entities`: List of exact identifiers (`O*NET`, `NHANES`, `PCL-5`, `PHQ-9`, `DPQ010`, `SOC-49`, `HRV`)
- `parser_pipeline`: `docling-tableformer` | `mineru` | `pymupdf-layout` | `markdown-normalizer`
- `source_sha256`, `ingested_at` (`YYYY-MM-DD`)

## Parser Routing Matrix
- **Docling (IBM MIT, CPU ONNX + TableFormer):** Preferred when `docling` CLI is installed for table-heavy PDFs.
- **MinerU (`magic-pdf`, GPU UniMERNet):** Preferred for equation-dense LaTeX preprints.
- **PyMuPDF Layout (`pymupdf`):** Fast zero-download default for clean born-digital PDFs and single-column manuscripts.

## Chunking & Zero-Cost Contextual Breadcrumb
Every chunk is segmented along `#`/`##`/`###` headings (`350–500` tokens, `~60`-token sentence overlap, atomic tables/math up to `1,000` tokens) and prefixed deterministically with:
`[Doc: <citation_key> | DOI: <doi> | Tier: <evidence_tier> | Kind: <kind> | Section: <H1 > H2> | Entities: <entities>]`
