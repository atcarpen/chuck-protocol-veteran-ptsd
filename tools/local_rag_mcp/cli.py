"""CLI entrypoint for zero-API-cost Local Hybrid RAG and DuckDB analytical queries."""

from __future__ import annotations

import argparse
import json
import os
import sys
import warnings

os.environ.setdefault("TQDM_DISABLE", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

from rag_engine import HybridRAGEngine


def main() -> int:
    parser = argparse.ArgumentParser(description="Local Hybrid RAG + DuckDB CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_idx = sub.add_parser("index", help="Incremental SHA-256 vault indexing")
    p_idx.add_argument("--force", action="store_true", help="Force full reindex")

    p_srch = sub.add_parser("search", help="Hybrid BM25 + dense + RRF + Cross-Encoder search")
    p_srch.add_argument("query", type=str)
    p_srch.add_argument("--top-k", type=int, default=6)
    p_srch.add_argument("--domain-tag", type=str, default="")
    p_srch.add_argument("--evidence-tier", type=str, default="")
    p_srch.add_argument("--kind", type=str, default="")
    p_srch.add_argument("--status", type=str, default="active")

    p_neg = sub.add_parser("negatives", help="Search negative results and falsified hypotheses")
    p_neg.add_argument("query", type=str)
    p_neg.add_argument("--top-k", type=int, default=5)

    p_sec = sub.add_parser("section", help="Read exact line-numbered section slice")
    p_sec.add_argument("file_path", type=str)
    p_sec.add_argument("--anchor", type=str, default="")
    p_sec.add_argument("--start-line", type=int, default=0)
    p_sec.add_argument("--end-line", type=int, default=0)

    p_sql = sub.add_parser("sql", help="Run read-only DuckDB SQL over workspace CSV/Parquet tables")
    p_sql.add_argument("sql_query", type=str)
    p_sql.add_argument("--max-rows", type=int, default=50)

    sub.add_parser("stats", help="Show SQLite RAG vault statistics")

    args = parser.parse_args()
    engine = HybridRAGEngine()

    if args.cmd == "index":
        out = engine.reindex_vault(force=args.force)
    elif args.cmd == "search":
        out = engine.search_hybrid(
            query=args.query,
            top_k=args.top_k,
            domain_tag=args.domain_tag,
            evidence_tier=args.evidence_tier,
            kind=args.kind,
            status=args.status,
        )
    elif args.cmd == "negatives":
        out = engine.search_negative_results(query=args.query, top_k=args.top_k)
    elif args.cmd == "section":
        out = engine.get_section_lines(
            file_path=args.file_path,
            anchor_or_heading=args.anchor,
            start_line=args.start_line,
            end_line=args.end_line,
        )
    elif args.cmd == "sql":
        out = engine.query_tabular_sql(sql_query=args.sql_query, max_rows=args.max_rows)
    elif args.cmd == "stats":
        out = engine.stats()
    else:
        return 2

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if "error" not in out else 1


if __name__ == "__main__":
    raise SystemExit(main())
