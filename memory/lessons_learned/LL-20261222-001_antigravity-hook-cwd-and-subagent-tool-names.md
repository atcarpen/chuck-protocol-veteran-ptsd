---
doc_id: "LL-20261222-001"
citation_key: "LL-20261222-001"
title: "Windows .agents/hooks.json CWD Resolution, Strict ProtoJSON Stop Output, and Mapped Subagent Tool Names"
date: "2026-12-22"
category: "tool_quirk"
phase: "scoping"
evidence_tier: "internal_empirical"
kind: "lesson_learned"
status: "active"
exposure_count: 2
recurrence_count: 2
graduated_to: ".agents/hooks.json#guard-and-lint"
superseded_by: ""
domain_tags: ["antigravity", "hooks", "subagents", "windows", "protojson"]
key_entities: ["hooks.json", "PreToolUse", "PostToolUse", "Stop", "subagents.md"]
---
# Lesson: Windows Hook CWD, Strict ProtoJSON, and Mapped Subagent Tools

## Causal Invariant {#sec-invariant}
`[LL-20261222-001]` ∵ Antigravity executes `.agents/hooks.json` with working directory set to `.agents/` (not workspace root), parses `stdout` strictly as camelCase protojson (`Stop` requires `"decision"`), and hangs custom subagents if `.agents/agents/*.md` lists unmapped tools (`list_dir`, `find_by_name`) → ∴ Invoke hook scripts via `python ../scripts/hooks/<script>.py`, emit exact protojson (`{"decision": "allow"}` / `{}`), and enforce mapped tool allowlists deterministically in `guard_and_lint.py`.

## Environment Check {#sec-env-check}
Verified directly against official Antigravity `agy-customizations/docs/hooks.md` and live `https://antigravity.google/docs/subagents.md` before deploying workspace customizations.

## Empirical Verification {#sec-verification}
Automated via `scripts/hooks/guard_and_lint.py` (`PreToolUse`) and tested from `cwd=".agents"` in the workspace verification suite. Confirmed live on 2026-12-22 that `call_mcp_tool` fails subagent executor construction (`unknown component: tool "call_mcp_tool" not found in registry`); omit `tools:` when `invoke_subagent`/MCP access is needed (default components), or restrict explicit `tools:` strictly to `{read_file, write_file, edit_file, run_command, send_message}`. Also confirmed that Antigravity App disallows nested `TypeName: "browser"` invocations from custom subagents; the primary Front Desk coordinator must invoke the built-in `browser` (`Model: "flash"`) directly while staging files into its own `<Artifact Directory Path>/browser_sandbox/`.

## Graduation Threshold ($D < N \cdot C$) {#sec-graduation}
- Already graduated into zero-token deterministic enforcement inside `.agents/hooks.json#guard-and-lint`; candidate for archival to `memory/archive/graduated_scars/` on next 10-session hygiene sweep.
