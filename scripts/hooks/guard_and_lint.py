"""PreToolUse hook: protects immutable drop zones and lints Antigravity rules, agents, and skills.

Runs via `python ../scripts/hooks/guard_and_lint.py` from `<workspace>/.agents` on Windows.
Outputs strict Antigravity PreToolUse protojson ONLY: {"decision": "allow"} or {"decision": "deny", "reason": "..."}.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]

VALID_RULE_TRIGGERS = {"always_on", "model_decision", "glob", "manual"}
VALID_AGENT_KEYS = {
    "name",
    "description",
    "tools",
    "excludeDefaultComponents",
    "mainAgent",
    "subagent",
    "model",
    "commandExecutionPolicy",
    "mcpServers",
    "skills",
    "plugins",
    "rules",
    "agents",
    "hooks",
}
VALID_AGENT_MODELS = {"inherit", "flash", "pro"}
VALID_MAPPED_TOOLS = {
    "read_file",
    "write_file",
    "edit_file",
    "run_command",
    "send_message",
}
INLINE_INCLUDE_RE = re.compile(r"@\[[^\]]+\]\([^)]+\)")


def _emit(decision: str, reason: str | None = None) -> int:
    payload: dict[str, str] = {"decision": decision}
    if reason:
        payload["reason"] = reason
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    return 0


def _parse_frontmatter(text: str) -> tuple[dict[str, Any] | None, str | None]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "Missing leading YAML frontmatter ('---')."
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "Unterminated YAML frontmatter block."
    try:
        data = yaml.safe_load("\n".join(lines[1:end_idx]))
    except Exception as exc:
        return None, f"Invalid YAML frontmatter: {exc}"
    if not isinstance(data, dict):
        return None, "YAML frontmatter must be a key-value mapping."
    return data, None


def _simulate_resulting_content(target_path: Path, tool_name: str, args: dict[str, Any]) -> str | None:
    if tool_name == "write_file":
        content = args.get("Content")
        if content is None:
            return None
        if args.get("Append") and target_path.exists():
            return target_path.read_text(encoding="utf-8", errors="replace") + str(content)
        return str(content)

    if tool_name == "edit_file" and target_path.exists():
        text = target_path.read_text(encoding="utf-8", errors="replace")
        edits = args.get("Edits")
        if isinstance(edits, list) and edits:
            for item in edits:
                if isinstance(item, dict) and "Target" in item and "Replacement" in item:
                    text = text.replace(str(item["Target"]), str(item["Replacement"]))
            return text
        if "Target" in args and "Replacement" in args:
            return text.replace(str(args["Target"]), str(args["Replacement"]))
    return None


def _validate_content(rel_posix: str, content: str) -> str | None:
    byte_len = len(content.encode("utf-8"))
    line_count = len(content.splitlines())

    # 1. Root AGENTS.md
    if rel_posix == "AGENTS.md":
        if byte_len > 8000:
            return f"AGENTS.md exceeds 8,000-byte constitution ceiling ({byte_len} bytes). Move details to .agents/rules/."
        if INLINE_INCLUDE_RE.search(content):
            return "AGENTS.md must use canonical @filename pointers rather than @[label](path) inline includes."
        return None

    # 2. .agents/rules/*.md
    if rel_posix.startswith(".agents/rules/") and rel_posix.endswith(".md"):
        sub_parts = Path(rel_posix).relative_to(".agents/rules").parts
        if len(sub_parts) > 1:
            return f"Nested rule path '{rel_posix}' is ignored by Antigravity flat directory scan. Place rules directly under .agents/rules/*.md."
        if byte_len >= 24000:
            return f"Rule '{rel_posix}' reaches or exceeds 24,000-byte silent truncation limit ({byte_len} bytes)."
        if INLINE_INCLUDE_RE.search(content):
            return f"Rule '{rel_posix}' contains @[label](path) inline expansion; use bare @filename pointers to avoid 24 KB truncation."
        fm, err = _parse_frontmatter(content)
        if err or fm is None:
            return f"Rule '{rel_posix}': {err}"
        trig = fm.get("trigger")
        if trig not in VALID_RULE_TRIGGERS:
            return f"Rule '{rel_posix}' has invalid trigger '{trig}'. Must be snake_case in {sorted(VALID_RULE_TRIGGERS)}."
        if trig == "model_decision" and not str(fm.get("description", "")).strip():
            return f"Rule '{rel_posix}' with trigger 'model_decision' requires a non-empty 'description'."
        if trig == "glob" and not (str(fm.get("globs", "")).strip() or str(fm.get("glob", "")).strip()):
            return f"Rule '{rel_posix}' with trigger 'glob' requires 'globs' (or 'glob')."
        return None

    # 3. .agents/agents/*.md
    if rel_posix.startswith(".agents/agents/") and rel_posix.endswith(".md"):
        if byte_len >= 24000:
            return f"Custom subagent '{rel_posix}' exceeds 24,000-byte ceiling ({byte_len} bytes)."
        fm, err = _parse_frontmatter(content)
        if err or fm is None:
            return f"Custom subagent '{rel_posix}': {err}"
        unknown_keys = sorted(set(fm.keys()) - VALID_AGENT_KEYS)
        if unknown_keys:
            return f"Custom subagent '{rel_posix}' has unrecognized frontmatter keys: {unknown_keys}."
        if not str(fm.get("name", "")).strip():
            return f"Custom subagent '{rel_posix}' requires 'name'."
        desc = str(fm.get("description", "")).strip()
        if not desc:
            return f"Custom subagent '{rel_posix}' requires 'description'."
        if len(desc) > 350:
            return f"Custom subagent '{rel_posix}' description ({len(desc)} chars) exceeds 350-char customization budget guardrail."
        model = fm.get("model")
        if model is not None and model not in VALID_AGENT_MODELS:
            return f"Custom subagent '{rel_posix}' has invalid model '{model}'. Allowed: {sorted(VALID_AGENT_MODELS)}."
        tools = fm.get("tools")
        if isinstance(tools, list):
            bad_tools = [t for t in tools if t not in VALID_MAPPED_TOOLS]
            if bad_tools:
                return f"Custom subagent '{rel_posix}' lists unmapped tool(s) {bad_tools} (known subagent hang bug)."
        return None

    # 4. .agents/skills/*/SKILL.md
    if rel_posix.startswith(".agents/skills/") and rel_posix.endswith("/SKILL.md"):
        if byte_len >= 24000 or line_count >= 500:
            return f"Skill '{rel_posix}' exceeds progressive-disclosure cap ({line_count} lines, {byte_len} bytes; limit <500 lines / <24,000 bytes)."
        fm, err = _parse_frontmatter(content)
        if err or fm is None:
            return f"Skill '{rel_posix}': {err}"
        if not str(fm.get("name", "")).strip():
            return f"Skill '{rel_posix}' requires 'name'."
        desc = str(fm.get("description", "")).strip()
        if not desc:
            return f"Skill '{rel_posix}' requires 'description'."
        if len(desc) > 350:
            return f"Skill '{rel_posix}' description ({len(desc)} chars) exceeds 350-char customization budget guardrail."
        return None

    return None


def main() -> int:
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return _emit("allow")
        payload = json.loads(raw)
        tool_call = payload.get("toolCall") or {}
        tool_name = str(tool_call.get("name") or "")
        args = tool_call.get("args") or {}
        raw_path = args.get("Path") or args.get("path")
        if not raw_path:
            return _emit("allow")

        ws_paths = payload.get("workspacePaths") or []
        base_root = Path(ws_paths[0]).resolve() if ws_paths else ROOT
        target = Path(str(raw_path))
        if not target.is_absolute():
            target = (base_root / target).resolve()
        else:
            target = target.resolve()

        try:
            rel_posix = target.relative_to(base_root).as_posix()
        except ValueError:
            return _emit("allow")

        # Hard-block immutable raw drop zones and duplicate root GEMINI.md
        if rel_posix == "GEMINI.md":
            return _emit("deny", "Duplicate GEMINI.md is prohibited; consolidate always-on invariants in root AGENTS.md.")
        if (rel_posix.startswith("reference/inbox_pdfs/") and not rel_posix.endswith(".gitkeep")) or rel_posix == "reference/inbox_pdfs":
            return _emit("deny", "reference/inbox_pdfs/ is an immutable read-only raw PDF drop zone. Convert outputs to reference/corpus/.")
        if rel_posix.startswith("data/raw/") or rel_posix == "data/raw":
            return _emit("deny", "data/raw/ contains immutable baseline federal datasets and cannot be modified by agent writes.")

        content = _simulate_resulting_content(target, tool_name, args)
        if content is not None:
            violation = _validate_content(rel_posix, content)
            if violation:
                return _emit("deny", violation)

        return _emit("allow")
    except Exception:
        # Fail open on unexpected non-policy errors while preserving strict JSON stdout
        return _emit("allow")


if __name__ == "__main__":
    raise SystemExit(main())
