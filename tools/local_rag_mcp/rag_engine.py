"""Zero-API-cost Local Hybrid RAG (SQLite FTS5 + FastEmbed ONNX + sqlite-vec/NumPy) & DuckDB SQL engine."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Silence progress bars before importing fastembed so stdio MCP stdout stays pure JSON-RPC
os.environ.setdefault("TQDM_DISABLE", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import duckdb
import numpy as np

from chunker import ParsedDocument, parse_and_chunk_markdown

try:
    import sqlite_vec  # type: ignore
except Exception:
    sqlite_vec = None

EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBED_DIM = 384
RERANK_MODEL_NAME = "Xenova/ms-marco-MiniLM-L-6-v2"

DEFAULT_DOCS_DIRS = [
    "reference/corpus",
    "reference/datasets_meta",
    "memory/lessons_learned",
    "memory/negative_results",
    "memory/decisions",
]
DEFAULT_STANDALONE_FILES = [
    "memory/negative_results.md",
]
DEFAULT_EXCLUDE_DIRS = [
    "memory/archive",
    "local",
    ".git",
]

TECH_CODE_RE = re.compile(r"(?:[A-Z]{2,}[-*0-9]+[A-Za-z0-9]*|\b[A-Za-z]+\d+\b|\b\d+(?:\.\d+)?%\b)")
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.*-]{1,}")
MUTATING_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|COPY|ATTACH|DETACH|PRAGMA|EXPORT|IMPORT|TRUNCATE|REPLACE|MERGE|CALL|INSTALL|LOAD)\b",
    re.IGNORECASE,
)


def _workspace_root() -> Path:
    env_root = os.environ.get("RAG_WORKSPACE_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return Path(__file__).resolve().parents[2]


def _sanitize_fts5_query(query: str) -> str:
    """Escape tokens into double-quoted FTS5 terms joined by OR to prevent syntax injection."""
    raw_tokens = TOKEN_RE.findall(query)
    if not raw_tokens:
        cleaned = re.sub(r'["\']', " ", query).strip()
        return f'"{cleaned}"' if cleaned else '""'
    seen: list[str] = []
    for tok in raw_tokens:
        norm = tok.strip("-.*_")
        if len(norm) < 2:
            continue
        quoted = '"' + norm.replace('"', '""') + '"'
        if quoted not in seen:
            seen.append(quoted)
    return " OR ".join(seen[:24]) if seen else '""'


def _has_technical_identifiers(query: str) -> bool:
    return bool(TECH_CODE_RE.search(query))


class HybridRAGEngine:
    def __init__(self, workspace_root: Path | None = None, db_path: Path | None = None) -> None:
        self.root = (workspace_root or _workspace_root()).resolve()
        db_rel = os.environ.get("RAG_VAULT_DB", "local/rag_index/science_vault.db")
        self.db_path = (db_path or (self.root / db_rel)).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        cache_rel = os.environ.get("FASTEMBED_CACHE_PATH", "local/models_cache")
        self.cache_dir = (self.root / cache_rel).resolve()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ["FASTEMBED_CACHE_PATH"] = str(self.cache_dir)

        docs_env = os.environ.get("RAG_DOCS_DIRS", "")
        self.docs_dirs = [d.strip() for d in docs_env.split(",") if d.strip()] if docs_env else list(DEFAULT_DOCS_DIRS)

        excl_env = os.environ.get("RAG_EXCLUDE_DIRS", "")
        self.exclude_dirs = [d.strip().replace("\\", "/") for d in excl_env.split(",") if d.strip()] if excl_env else list(DEFAULT_EXCLUDE_DIRS)

        self._embedder: Any = None
        self._reranker: Any = None
        self.sqlite_vec_enabled = False
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        if sqlite_vec is not None:
            try:
                conn.enable_load_extension(True)
                sqlite_vec.load(conn)
                conn.enable_load_extension(False)
                self.sqlite_vec_enabled = True
            except Exception:
                self.sqlite_vec_enabled = False
        return conn

    def _init_db(self) -> None:
        schema_file = Path(__file__).resolve().parent / "schema.sql"
        schema_sql = schema_file.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema_sql)
            if self.sqlite_vec_enabled:
                try:
                    conn.execute(
                        f"CREATE VIRTUAL TABLE IF NOT EXISTS chunks_vec USING vec0("
                        f"chunk_id INTEGER PRIMARY KEY, "
                        f"embedding float[{EMBED_DIM}] distance_metric=cosine)"
                    )
                except Exception:
                    self.sqlite_vec_enabled = False

    def _get_embedder(self) -> Any:
        if self._embedder is None:
            from fastembed import TextEmbedding

            self._embedder = TextEmbedding(
                model_name=EMBED_MODEL_NAME,
                cache_dir=str(self.cache_dir),
            )
        return self._embedder

    def _get_reranker(self) -> Any:
        if self._reranker is None:
            from fastembed.rerank.cross_encoder import TextCrossEncoder

            self._reranker = TextCrossEncoder(
                model_name=RERANK_MODEL_NAME,
                cache_dir=str(self.cache_dir),
            )
        return self._reranker

    def _embed_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, EMBED_DIM), dtype=np.float32)
        embedder = self._get_embedder()
        vecs = np.asarray(list(embedder.embed(texts)), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        return vecs / norms

    def _is_excluded(self, rel_path: str) -> bool:
        norm = rel_path.replace("\\", "/").lstrip("./")
        for ex in self.exclude_dirs:
            ex_norm = ex.strip("/")
            if norm == ex_norm or norm.startswith(ex_norm + "/"):
                return True
        return False

    def _discover_markdown_files(self) -> list[tuple[Path, str]]:
        found: dict[str, Path] = {}
        for rel_dir in self.docs_dirs:
            d = (self.root / rel_dir).resolve()
            if not d.exists() or not d.is_dir():
                continue
            for md in sorted(d.rglob("*.md")):
                rel = md.relative_to(self.root).as_posix()
                if not self._is_excluded(rel):
                    found[rel] = md
        for rel_file in DEFAULT_STANDALONE_FILES:
            f = (self.root / rel_file).resolve()
            if f.exists() and f.is_file():
                rel = f.relative_to(self.root).as_posix()
                if not self._is_excluded(rel):
                    found[rel] = f
        return [(found[k], k) for k in sorted(found)]

    def reindex_vault(self, force: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        files = self._discover_markdown_files()
        live_paths = {rel for _, rel in files}

        indexed_docs = 0
        skipped_docs = 0
        deleted_docs = 0
        total_chunks_written = 0

        with self._connect() as conn:
            existing = {
                row["file_path"]: (row["doc_id"], row["file_sha256"])
                for row in conn.execute("SELECT doc_id, file_path, file_sha256 FROM documents").fetchall()
            }

            # Prune removed files
            for old_path, (old_doc_id, _) in existing.items():
                if old_path not in live_paths:
                    if self.sqlite_vec_enabled:
                        old_cids = [
                            r["chunk_id"]
                            for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_id = ?", (old_doc_id,)).fetchall()
                        ]
                        for cid in old_cids:
                            conn.execute("DELETE FROM chunks_vec WHERE chunk_id = ?", (cid,))
                    conn.execute("DELETE FROM documents WHERE doc_id = ?", (old_doc_id,))
                    deleted_docs += 1

            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            for abs_path, rel_path in files:
                parsed: ParsedDocument = parse_and_chunk_markdown(abs_path, rel_path)
                prev = existing.get(rel_path)
                if not force and prev is not None and prev[1] == parsed.file_sha256:
                    skipped_docs += 1
                    continue

                # Delete old rows for this file or doc_id
                if prev is not None:
                    old_doc_id = prev[0]
                    if self.sqlite_vec_enabled:
                        for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_id = ?", (old_doc_id,)).fetchall():
                            conn.execute("DELETE FROM chunks_vec WHERE chunk_id = ?", (r["chunk_id"],))
                    conn.execute("DELETE FROM documents WHERE doc_id = ?", (old_doc_id,))
                # Handle potential duplicate doc_id from moved file
                dup = conn.execute("SELECT doc_id FROM documents WHERE doc_id = ?", (parsed.doc_id,)).fetchone()
                if dup is not None:
                    if self.sqlite_vec_enabled:
                        for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_id = ?", (parsed.doc_id,)).fetchall():
                            conn.execute("DELETE FROM chunks_vec WHERE chunk_id = ?", (r["chunk_id"],))
                    conn.execute("DELETE FROM documents WHERE doc_id = ?", (parsed.doc_id,))

                conn.execute(
                    """
                    INSERT INTO documents (
                        doc_id, file_path, citation_key, title, doi, year,
                        evidence_tier, kind, status, domain_tags_json,
                        key_entities_json, file_sha256, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        parsed.doc_id,
                        parsed.file_path,
                        parsed.citation_key,
                        parsed.title,
                        parsed.doi,
                        parsed.year,
                        parsed.evidence_tier,
                        parsed.kind,
                        parsed.status,
                        json.dumps(parsed.domain_tags),
                        json.dumps(parsed.key_entities),
                        parsed.file_sha256,
                        now_iso,
                    ),
                )

                texts = [c.contextualized_text for c in parsed.chunks]
                embeddings = self._embed_texts(texts) if texts else np.zeros((0, EMBED_DIM), dtype=np.float32)

                for idx, chunk in enumerate(parsed.chunks):
                    emb_vec = embeddings[idx].astype(np.float32)
                    emb_bytes = emb_vec.tobytes()
                    cur = conn.execute(
                        """
                        INSERT INTO chunks (
                            doc_id, chunk_index, section_breadcrumb, anchor_id,
                            start_line, end_line, chunk_sha256, contextualized_text,
                            raw_text, embedding_blob, embedding_dim
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            parsed.doc_id,
                            chunk.chunk_index,
                            chunk.section_breadcrumb,
                            chunk.anchor_id,
                            chunk.start_line,
                            chunk.end_line,
                            chunk.chunk_sha256,
                            chunk.contextualized_text,
                            chunk.raw_text,
                            emb_bytes,
                            EMBED_DIM,
                        ),
                    )
                    cid = int(cur.lastrowid)
                    if self.sqlite_vec_enabled:
                        try:
                            conn.execute(
                                "INSERT INTO chunks_vec(chunk_id, embedding) VALUES (?, ?)",
                                (cid, emb_bytes),
                            )
                        except Exception:
                            pass
                    total_chunks_written += 1

                indexed_docs += 1

            conn.commit()
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "status": "ok",
            "db_path": str(self.db_path),
            "sqlite_vec_enabled": self.sqlite_vec_enabled,
            "embed_model": EMBED_MODEL_NAME,
            "rerank_model": RERANK_MODEL_NAME,
            "indexed_docs": indexed_docs,
            "skipped_unchanged_docs": skipped_docs,
            "deleted_docs": deleted_docs,
            "chunks_written": total_chunks_written,
            "total_docs_in_vault": int(doc_count),
            "total_chunks_in_vault": int(chunk_count),
            "elapsed_ms": elapsed_ms,
        }

    def stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            docs = conn.execute(
                "SELECT doc_id, file_path, kind, evidence_tier, status FROM documents ORDER BY file_path"
            ).fetchall()
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        db_bytes = self.db_path.stat().st_size if self.db_path.exists() else 0
        return {
            "db_path": str(self.db_path),
            "db_size_kb": round(db_bytes / 1024.0, 1),
            "sqlite_vec_enabled": self.sqlite_vec_enabled,
            "embed_model": EMBED_MODEL_NAME,
            "rerank_model": RERANK_MODEL_NAME,
            "total_documents": len(docs),
            "total_chunks": int(chunk_count),
            "documents": [dict(r) for r in docs],
        }

    def search_hybrid(
        self,
        query: str,
        top_k: int = 6,
        domain_tag: str = "",
        evidence_tier: str = "",
        kind: str = "",
        status: str = "active",
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        top_k = max(1, min(int(top_k), 8))

        with self._connect() as conn:
            total_chunks = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            if total_chunks == 0:
                self.reindex_vault(force=False)

            filters = []
            params: list[Any] = []
            if status:
                filters.append("d.status = ?")
                params.append(status.lower())
            if evidence_tier:
                filters.append("d.evidence_tier = ?")
                params.append(evidence_tier)
            if kind:
                filters.append("d.kind = ?")
                params.append(kind)
            if domain_tag:
                filters.append("LOWER(d.domain_tags_json) LIKE ?")
                params.append(f"%{domain_tag.lower()}%")

            where_sql = ("WHERE " + " AND ".join(filters)) if filters else ""

            # 1. Lexical BM25 via FTS5
            fts_query = _sanitize_fts5_query(query)
            bm25_ranks: dict[int, int] = {}
            bm25_scores: dict[int, float] = {}
            try:
                fts_sql = f"""
                    SELECT c.chunk_id, bm25(chunks_fts) AS bm25_score
                    FROM chunks_fts
                    JOIN chunks c ON c.chunk_id = chunks_fts.rowid
                    JOIN documents d ON d.doc_id = c.doc_id
                    {where_sql}
                    {"AND" if where_sql else "WHERE"} chunks_fts MATCH ?
                    ORDER BY bm25_score ASC
                    LIMIT 50
                """
                rows = conn.execute(fts_sql, [*params, fts_query]).fetchall()
                for rank_i, r in enumerate(rows, start=1):
                    cid = int(r["chunk_id"])
                    bm25_ranks[cid] = rank_i
                    bm25_scores[cid] = float(-r["bm25_score"])
            except sqlite3.OperationalError:
                pass

            # 2. Dense semantic search (vectorized float32 cosine over filtered candidate pool)
            q_vec = self._embed_texts([query])[0]
            vec_sql = f"""
                SELECT c.chunk_id, c.embedding_blob
                FROM chunks c
                JOIN documents d ON d.doc_id = c.doc_id
                {where_sql}
                {"AND" if where_sql else "WHERE"} c.embedding_blob IS NOT NULL
            """
            vec_rows = conn.execute(vec_sql, params).fetchall()

            vec_ranks: dict[int, int] = {}
            vec_scores: dict[int, float] = {}
            emb_lookup: dict[int, np.ndarray] = {}

            if vec_rows:
                cids = [int(r["chunk_id"]) for r in vec_rows]
                mat = np.vstack([np.frombuffer(r["embedding_blob"], dtype=np.float32) for r in vec_rows])
                sims = mat @ q_vec
                order = np.argsort(-sims)[:50]
                for rank_i, pos in enumerate(order, start=1):
                    cid = cids[int(pos)]
                    vec_ranks[cid] = rank_i
                    vec_scores[cid] = float(sims[int(pos)])
                    emb_lookup[cid] = mat[int(pos)]

            # 3. Adaptive Reciprocal Rank Fusion (k=60)
            k_rrf = 60.0
            if _has_technical_identifiers(query):
                w_vec, w_fts = 0.35, 0.65
                fusion_mode = "adaptive_identifier_lexical_boost"
            else:
                w_vec, w_fts = 0.60, 0.40
                fusion_mode = "standard_semantic_hybrid"

            candidate_ids = set(bm25_ranks.keys()) | set(vec_ranks.keys())
            if not candidate_ids:
                return {
                    "query": query,
                    "fusion_mode": fusion_mode,
                    "fts5_query": fts_query,
                    "results": [],
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                }

            rrf_scores: dict[int, float] = {}
            for cid in candidate_ids:
                score = 0.0
                if cid in vec_ranks:
                    score += w_vec / (k_rrf + vec_ranks[cid])
                if cid in bm25_ranks:
                    score += w_fts / (k_rrf + bm25_ranks[cid])
                rrf_scores[cid] = score

            top25_ids = sorted(candidate_ids, key=lambda c: rrf_scores[c], reverse=True)[:25]
            placeholders = ",".join("?" for _ in top25_ids)
            meta_rows = conn.execute(
                f"""
                SELECT c.chunk_id, c.doc_id, c.section_breadcrumb, c.anchor_id,
                       c.start_line, c.end_line, c.contextualized_text, c.raw_text,
                       c.embedding_blob,
                       d.file_path, d.citation_key, d.title, d.doi, d.year,
                       d.evidence_tier, d.kind, d.status, d.domain_tags_json
                FROM chunks c
                JOIN documents d ON d.doc_id = c.doc_id
                WHERE c.chunk_id IN ({placeholders})
                """,
                top25_ids,
            ).fetchall()

        meta_map = {int(r["chunk_id"]): dict(r) for r in meta_rows}
        ordered_candidates = [meta_map[cid] for cid in top25_ids if cid in meta_map]

        # 4. Local ONNX Cross-Encoder Rerank
        reranker = self._get_reranker()
        passages = [c["contextualized_text"] for c in ordered_candidates]
        ce_scores = [float(s) for s in reranker.rerank(query, passages)]
        for cand, ce in zip(ordered_candidates, ce_scores):
            cand["rerank_score"] = ce
            cand["rrf_score"] = rrf_scores[cand["chunk_id"]]
            cand["vec_score"] = vec_scores.get(cand["chunk_id"], 0.0)
            cand["bm25_score"] = bm25_scores.get(cand["chunk_id"], 0.0)
            if cand["chunk_id"] not in emb_lookup and cand["embedding_blob"]:
                emb_lookup[cand["chunk_id"]] = np.frombuffer(cand["embedding_blob"], dtype=np.float32)

        # Normalize rerank scores to [0, 1] via logistic sigmoid for MMR blending
        def _sigmoid(x: float) -> float:
            if x >= 0:
                z = float(np.exp(-x))
                return 1.0 / (1.0 + z)
            z = float(np.exp(x))
            return z / (1.0 + z)

        # 5. Maximal Marginal Relevance (MMR, lambda=0.75) deduplication
        lam = 0.75
        remaining = list(ordered_candidates)
        selected: list[dict[str, Any]] = []
        while remaining and len(selected) < top_k:
            best_idx = 0
            best_mmr = -1e9
            for idx, cand in enumerate(remaining):
                rel = _sigmoid(cand["rerank_score"])
                if not selected:
                    mmr = rel
                else:
                    c_emb = emb_lookup.get(cand["chunk_id"])
                    max_sim = 0.0
                    if c_emb is not None:
                        for prev in selected:
                            p_emb = emb_lookup.get(prev["chunk_id"])
                            if p_emb is not None:
                                sim = float(np.dot(c_emb, p_emb))
                                if sim > max_sim:
                                    max_sim = sim
                    mmr = lam * rel - (1.0 - lam) * max_sim
                if mmr > best_mmr:
                    best_mmr = mmr
                    best_idx = idx
            selected.append(remaining.pop(best_idx))

        results = []
        for item in selected:
            results.append(
                {
                    "doc_id": item["doc_id"],
                    "citation_key": item["citation_key"],
                    "title": item["title"],
                    "file_path": item["file_path"],
                    "start_line": int(item["start_line"]),
                    "end_line": int(item["end_line"]),
                    "section_breadcrumb": item["section_breadcrumb"],
                    "anchor_id": item["anchor_id"],
                    "doi": item["doi"],
                    "evidence_tier": item["evidence_tier"],
                    "kind": item["kind"],
                    "domain_tags": json.loads(item["domain_tags_json"] or "[]"),
                    "rerank_score": round(float(item["rerank_score"]), 4),
                    "rrf_score": round(float(item["rrf_score"]), 5),
                    "vec_score": round(float(item["vec_score"]), 4),
                    "bm25_score": round(float(item["bm25_score"]), 4),
                    "excerpt": item["raw_text"],
                }
            )

        return {
            "query": query,
            "fusion_mode": fusion_mode,
            "weights": {"vec": w_vec, "fts": w_fts},
            "fts5_query": fts_query,
            "returned": len(results),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "results": results,
        }

    def search_negative_results(self, query: str, top_k: int = 5) -> dict[str, Any]:
        return self.search_hybrid(
            query=query,
            top_k=min(max(int(top_k), 1), 8),
            kind="negative_result",
            status="active",
        )

    def get_section_lines(
        self,
        file_path: str,
        anchor_or_heading: str = "",
        start_line: int = 0,
        end_line: int = 0,
    ) -> dict[str, Any]:
        target = (self.root / file_path).resolve()
        try:
            target.relative_to(self.root)
        except ValueError:
            return {"error": "Access denied: path outside workspace root."}
        if not target.exists() or not target.is_file():
            return {"error": f"File not found: {file_path}"}

        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
        total = len(lines)

        if start_line > 0 and end_line >= start_line:
            s = max(1, start_line)
            e = min(total, end_line, s + 250)
            numbered = [f"{i}: {lines[i - 1]}" for i in range(s, e + 1)]
            return {
                "file_path": target.relative_to(self.root).as_posix(),
                "start_line": s,
                "end_line": e,
                "total_lines": total,
                "content": "\n".join(numbered),
            }

        if anchor_or_heading:
            needle = anchor_or_heading.strip().lower()
            match_idx = None
            match_level = 6
            for idx, ln in enumerate(lines):
                low = ln.lower()
                if needle in low:
                    match_idx = idx
                    hm = re.match(r"^(#{1,6})\s+", ln)
                    if hm:
                        match_level = len(hm.group(1))
                    break
            if match_idx is None:
                return {"error": f"Anchor or heading '{anchor_or_heading}' not found in {file_path}"}

            end_idx = min(total - 1, match_idx + 120)
            if lines[match_idx].startswith("#"):
                for j in range(match_idx + 1, total):
                    hm = re.match(r"^(#{1,6})\s+", lines[j])
                    if hm and len(hm.group(1)) <= match_level:
                        end_idx = j - 1
                        break
            s = match_idx + 1
            e = min(total, end_idx + 1)
            numbered = [f"{i}: {lines[i - 1]}" for i in range(s, e + 1)]
            return {
                "file_path": target.relative_to(self.root).as_posix(),
                "matched": anchor_or_heading,
                "start_line": s,
                "end_line": e,
                "total_lines": total,
                "content": "\n".join(numbered),
            }

        e = min(total, 120)
        numbered = [f"{i}: {lines[i - 1]}" for i in range(1, e + 1)]
        return {
            "file_path": target.relative_to(self.root).as_posix(),
            "start_line": 1,
            "end_line": e,
            "total_lines": total,
            "content": "\n".join(numbered),
        }

    def query_tabular_sql(self, sql_query: str, max_rows: int = 50) -> dict[str, Any]:
        cleaned = sql_query.strip().rstrip(";")
        if not cleaned:
            return {"error": "Empty SQL query."}
        if MUTATING_SQL_RE.search(cleaned):
            return {"error": "Read-only violation: only SELECT / WITH / DESCRIBE / SHOW queries are permitted."}
        if not re.match(r"^(SELECT|WITH|DESCRIBE|SHOW|SUMMARIZE)\b", cleaned, re.IGNORECASE):
            return {"error": "Query must begin with SELECT, WITH, DESCRIBE, SHOW, or SUMMARIZE."}

        max_rows = max(1, min(int(max_rows), 200))
        con = duckdb.connect(database=":memory:")
        registered_views: dict[str, str] = {}

        scan_roots = [
            self.root / "data" / "processed",
            self.root / "reference" / "datasets",
            self.root / "workbench_exports" / "runs",
        ]
        for sroot in scan_roots:
            if not sroot.exists():
                continue
            for ext, reader in (("*.csv", "read_csv_auto"), ("*.parquet", "read_parquet")):
                for fpath in sorted(sroot.rglob(ext)):
                    rel = fpath.relative_to(self.root).as_posix()
                    base_name = re.sub(r"[^A-Za-z0-9_]+", "_", fpath.stem).strip("_").lower()
                    if not base_name or base_name[0].isdigit():
                        base_name = f"tbl_{base_name}"
                    view_name = base_name
                    if view_name in registered_views:
                        parent_slug = re.sub(r"[^A-Za-z0-9_]+", "_", fpath.parent.name).strip("_").lower()
                        view_name = f"{parent_slug}_{base_name}"
                    safe_path = str(fpath.resolve()).replace("'", "''")
                    try:
                        con.execute(f"CREATE VIEW \"{view_name}\" AS SELECT * FROM {reader}('{safe_path}')")
                        registered_views[view_name] = rel
                    except Exception:
                        pass

        try:
            t0 = time.perf_counter()
            cur = con.execute(cleaned)
            cols = [desc[0] for desc in cur.description] if cur.description else []
            rows_raw = cur.fetchmany(max_rows + 1)
            truncated = len(rows_raw) > max_rows
            rows_raw = rows_raw[:max_rows]
            rows = [
                {col: (val.item() if hasattr(val, "item") else val) for col, val in zip(cols, row)}
                for row in rows_raw
            ]
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            return {
                "status": "ok",
                "registered_views": registered_views,
                "columns": cols,
                "row_count": len(rows),
                "truncated": truncated,
                "elapsed_ms": elapsed_ms,
                "rows": rows,
            }
        except Exception as exc:
            return {
                "error": str(exc),
                "registered_views": registered_views,
            }
        finally:
            con.close()
