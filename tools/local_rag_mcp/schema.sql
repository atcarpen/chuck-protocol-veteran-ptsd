PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    file_path TEXT NOT NULL UNIQUE,
    citation_key TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    doi TEXT NOT NULL DEFAULT '',
    year INTEGER,
    evidence_tier TEXT NOT NULL DEFAULT 'internal_empirical',
    kind TEXT NOT NULL DEFAULT 'reference',
    status TEXT NOT NULL DEFAULT 'active',
    domain_tags_json TEXT NOT NULL DEFAULT '[]',
    key_entities_json TEXT NOT NULL DEFAULT '[]',
    file_sha256 TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    section_breadcrumb TEXT NOT NULL,
    anchor_id TEXT NOT NULL DEFAULT '',
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    chunk_sha256 TEXT NOT NULL UNIQUE,
    contextualized_text TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    embedding_blob BLOB,
    embedding_dim INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
CREATE INDEX IF NOT EXISTS idx_documents_kind ON documents(kind);
CREATE INDEX IF NOT EXISTS idx_documents_tier ON documents(evidence_tier);
CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id);

-- Built-in SQLite FTS5 BM25 lexical index (k1=1.2, b=0.75)
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    contextualized_text,
    section_breadcrumb,
    anchor_id,
    content='chunks',
    content_rowid='chunk_id',
    tokenize='porter unicode61'
);

CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, contextualized_text, section_breadcrumb, anchor_id)
    VALUES (new.chunk_id, new.contextualized_text, new.section_breadcrumb, new.anchor_id);
END;

CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, contextualized_text, section_breadcrumb, anchor_id)
    VALUES ('delete', old.chunk_id, old.contextualized_text, old.section_breadcrumb, old.anchor_id);
END;

CREATE TRIGGER IF NOT EXISTS chunks_au AFTER UPDATE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, contextualized_text, section_breadcrumb, anchor_id)
    VALUES ('delete', old.chunk_id, old.contextualized_text, old.section_breadcrumb, old.anchor_id);
    INSERT INTO chunks_fts(rowid, contextualized_text, section_breadcrumb, anchor_id)
    VALUES (new.chunk_id, new.contextualized_text, new.section_breadcrumb, new.anchor_id);
END;
