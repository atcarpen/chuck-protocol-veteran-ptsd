"""Stdio MCP server exposing zero-API-cost Local Hybrid RAG and DuckDB analytical SQL tools."""

from __future__ import annotations

import json
import logging
import os
import sys
import warnings

# Guarantee zero non-JSON-RPC noise on stdout
os.environ.setdefault("TQDM_DISABLE", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
warnings.filterwarnings("ignore")
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

try:
    from mcp.server.mcpserver import MCPServer as _MCPServerClass
except ImportError:
    from mcp.server.fastmcp import FastMCP as _MCPServerClass  # type: ignore

from rag_engine import HybridRAGEngine

mcp = _MCPServerClass("local-hybrid-rag")
_engine: HybridRAGEngine | None = None


def _get_engine() -> HybridRAGEngine:
    global _engine
    if _engine is None:
        _engine = HybridRAGEngine()
    return _engine


@mcp.tool()
def search_hybrid(
    query: str,
    top_k: int = 6,
    domain_tag: str = "",
    evidence_tier: str = "",
    kind: str = "",
    status: str = "active",
) -> str:
    """Run hybrid SQLite FTS5 BM25 + FastEmbed ONNX dense cosine + adaptive RRF + cross-encoder rerank search (capped <= 8 chunks)."""
    result = _get_engine().search_hybrid(
        query=query,
        top_k=top_k,
        domain_tag=domain_tag,
        evidence_tier=evidence_tier,
        kind=kind,
        status=status,
    )
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
def search_negative_results(query: str, top_k: int = 5) -> str:
    """Search active falsified hypotheses, excluded acronyms/dead ends, and quarantined citations in memory/negative_results."""
    result = _get_engine().search_negative_results(query=query, top_k=top_k)
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
def get_section_lines(
    file_path: str,
    anchor_or_heading: str = "",
    start_line: int = 0,
    end_line: int = 0,
) -> str:
    """Return exact line-numbered Markdown slices around a {#sec-...} / {#claim-...} anchor or explicit line range."""
    result = _get_engine().get_section_lines(
        file_path=file_path,
        anchor_or_heading=anchor_or_heading,
        start_line=start_line,
        end_line=end_line,
    )
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
def query_tabular_sql(sql_query: str, max_rows: int = 50) -> str:
    """Execute read-only DuckDB SQL over workspace CSV and Parquet datasets without vector-embedding tabular rows."""
    result = _get_engine().query_tabular_sql(sql_query=sql_query, max_rows=max_rows)
    return json.dumps(result, indent=2, ensure_ascii=False)


@mcp.tool()
def reindex_vault(force: bool = False) -> str:
    """Incrementally reindex Markdown files in reference/corpus, reference/datasets_meta, and active memory/ into science_vault.db."""
    result = _get_engine().reindex_vault(force=force)
    return json.dumps(result, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="stdio")
