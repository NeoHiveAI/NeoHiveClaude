#!/usr/bin/env python3
"""Tests for explore-neohive-guard.py.

Stdlib only, no test framework dependency. Run:

    python3 test_explore_neohive_guard.py

Each test pipes a PreToolUse payload into the script, as Claude Code does, and
reads the decision it prints."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

GUARD = Path(__file__).resolve().parent / "explore-neohive-guard.py"
PER_HIVE = "neohive-my-hive-2b76fc"


def run(payload):
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    out = subprocess.run([sys.executable, str(GUARD)], input=raw, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["hookSpecificOutput"] if out.stdout.strip() else None


def call(tool, agent_type="neohive:explore-neohive"):
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {}}
    if agent_type is not None:
        payload["agent_type"] = agent_type
    return run(payload)


class ExploreNeohiveGuardTest(unittest.TestCase):
    def test_allows_neohive_read_tools_under_a_per_hive_server_name(self):
        for tool in ("memory_recall", "memory_context", "list_indexes"):
            self.assertIsNone(call(f"mcp__{PER_HIVE}__{tool}"))

    def test_allows_neohive_read_tools_under_the_plain_server_name(self):
        self.assertIsNone(call("mcp__neohive__memory_recall"))

    def test_allows_a_project_level_copy_of_the_agent(self):
        self.assertIsNone(call(f"mcp__{PER_HIVE}__list_indexes", agent_type="explore-neohive"))

    def test_denies_neohive_write_tools(self):
        for tool in ("memory_store", "memory_forget"):
            decision = call(f"mcp__{PER_HIVE}__{tool}")
            self.assertEqual(decision["permissionDecision"], "deny")
            self.assertIn(tool, decision["permissionDecisionReason"])

    def test_denies_tools_from_other_mcp_servers(self):
        for tool in ("mcp__claude_ai_Gmail__send_message", "mcp__claude_ai_Slack__slack_send_message", "mcp__github__create_issue"):
            self.assertEqual(call(tool)["permissionDecision"], "deny")

    def test_denies_a_read_tool_name_on_a_server_that_is_not_neohive(self):
        self.assertEqual(call("mcp__other-memory__memory_recall")["permissionDecision"], "deny")

    def test_leaves_the_main_conversation_alone(self):
        self.assertIsNone(call("mcp__claude_ai_Gmail__send_message", agent_type=None))
        self.assertIsNone(call(f"mcp__{PER_HIVE}__memory_store", agent_type=None))

    def test_leaves_other_subagents_alone(self):
        self.assertIsNone(call("mcp__claude_ai_Slack__slack_send_message", agent_type="general-purpose"))

    def test_lets_through_input_it_cannot_parse(self):
        self.assertIsNone(run("not json"))
        self.assertIsNone(run("[]"))


if __name__ == "__main__":
    unittest.main()
