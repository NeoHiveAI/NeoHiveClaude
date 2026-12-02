#!/usr/bin/env python3
"""PreToolUse hook: limits the explore-neohive subagent to NeoHive's read tools.

Inside explore-neohive, only `memory_recall`, `memory_context` and
`list_indexes` from a server whose name contains "neohive" are allowed; every
other MCP tool is denied. Calls from anywhere else, and input that cannot be
parsed, pass through untouched.
"""

import json
import sys

AGENT_NAME = "explore-neohive"
READ_TOOLS = {"memory_recall", "memory_context", "list_indexes"}


def decide(payload: dict):
    """Return a deny reason for this call, or None to let it through."""
    agent_type = payload.get("agent_type") or ""
    # Plugin agents are reported as `neohive:explore-neohive`; a copy placed in
    # .claude/agents/ is reported as plain `explore-neohive`.
    if agent_type.split(":")[-1] != AGENT_NAME:
        return None
    tool = payload.get("tool_name") or ""
    parts = tool.split("__")
    if len(parts) != 3 or parts[0] != "mcp":
        return None
    server, name = parts[1], parts[2]
    if "neohive" in server and name in READ_TOOLS:
        return None
    return (
        f"explore-neohive only reads from NeoHive ({', '.join(sorted(READ_TOOLS))}); "
        f"{tool} is not available to it."
    )


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read())
    except Exception:
        return 0
    if not isinstance(payload, dict):
        return 0
    reason = decide(payload)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
