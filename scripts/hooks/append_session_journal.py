"""Stop hook: appends zero-token Tier-0 session telemetry to local/memory/journal/YYYY-MM-DD.jsonl.

Runs via `python ../scripts/hooks/append_session_journal.py` from `<workspace>/.agents` on Windows.
Outputs strict Antigravity Stop protojson ONLY: {"decision": "allow"} (any value != "continue" allows normal stop).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        ws_paths = payload.get("workspacePaths") or []
        base_root = Path(ws_paths[0]).resolve() if ws_paths else ROOT

        now = datetime.now(timezone.utc)
        journal_dir = base_root / "local" / "memory" / "journal"
        journal_dir.mkdir(parents=True, exist_ok=True)
        journal_file = journal_dir / f"{now.strftime('%Y-%m-%d')}.jsonl"

        last_input = str(payload.get("lastUserInput") or "")
        record = {
            "timestamp_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "conversationId": str(payload.get("conversationId") or ""),
            "modelName": str(payload.get("modelName") or ""),
            "terminationReason": str(payload.get("terminationReason") or ""),
            "fullyIdle": bool(payload.get("fullyIdle", True)),
            "executionNum": int(payload.get("executionNum", 0)),
            "lastUserInputSnippet": last_input[:200],
        }
        with journal_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass

    sys.stdout.write(json.dumps({"decision": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
