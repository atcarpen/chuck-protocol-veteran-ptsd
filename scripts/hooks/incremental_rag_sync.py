"""PostToolUse hook: debounced incremental local Hybrid RAG reindex when corpus or memory Markdown changes.

Runs via `python ../scripts/hooks/incremental_rag_sync.py` from `<workspace>/.agents` on Windows.
Outputs strict Antigravity PostToolUse protojson ONLY: {}.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEXED_PREFIXES = (
    "reference/corpus/",
    "reference/datasets_meta/",
    "memory/lessons_learned/",
    "memory/negative_results/",
    "memory/decisions/",
)
INDEXED_EXACT = {"memory/negative_results.md"}
DEBOUNCE_SECONDS = 2.0


def main() -> int:
    try:
        raw = sys.stdin.read()
        if raw.strip():
            payload = json.loads(raw)
            tool_call = payload.get("toolCall") or {}
            args = tool_call.get("args") or {}
            raw_path = args.get("Path") or args.get("path")
            ws_paths = payload.get("workspacePaths") or []
            base_root = Path(ws_paths[0]).resolve() if ws_paths else ROOT

            if raw_path and str(raw_path).lower().endswith(".md"):
                target = Path(str(raw_path))
                target = target.resolve() if target.is_absolute() else (base_root / target).resolve()
                try:
                    rel_posix = target.relative_to(base_root).as_posix()
                except ValueError:
                    rel_posix = ""

                if rel_posix in INDEXED_EXACT or any(rel_posix.startswith(p) for p in INDEXED_PREFIXES):
                    stamp_file = base_root / "local" / "state" / ".rag_sync_stamp"
                    stamp_file.parent.mkdir(parents=True, exist_ok=True)
                    now = time.time()
                    last_run = 0.0
                    if stamp_file.exists():
                        try:
                            last_run = float(stamp_file.read_text(encoding="utf-8").strip())
                        except Exception:
                            last_run = 0.0

                    if now - last_run >= DEBOUNCE_SECONDS:
                        stamp_file.write_text(f"{now:.3f}", encoding="utf-8")
                        subprocess.run(
                            [
                                "uv",
                                "run",
                                "--project",
                                str(base_root / "tools" / "local_rag_mcp"),
                                "python",
                                str(base_root / "tools" / "local_rag_mcp" / "cli.py"),
                                "index",
                            ],
                            cwd=str(base_root),
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            timeout=15,
                            check=False,
                        )
    except Exception:
        pass

    sys.stdout.write("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
