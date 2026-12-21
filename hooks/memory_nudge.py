#!/usr/bin/env python3
"""Catalyst's nudge on every message — the UserPromptSubmit hook (2026-12-22).

User: "the hook triggers, but the tool call and function inputs are defined by AI — based on the question and who the user
is it might pull engineering or business facts, and relevant expertise" · "can it simply say trigger company brain and
figure out". So the hook searches nothing itself: before Claude reads a message it adds one line saying what Catalyst
knows and to check it when it bears on the message; Claude picks the tools and their inputs. The memory tools answer in
any tab, a tab with no Mindspace too (the server reads the person's own memory from their home; the tab is not moved, so
its coding-session sync goes on).

- Every substantive message gets the short line; the first of a session (and the first after the conversation is
  compacted — the note left the context with what was compacted) gets the fuller note with the tool names.
- Skipped: a message under 12 characters, a slash command, a ``!`` shell line, a ``#`` note, and a machine where nobody
  ever signed in to Catalyst (no sign-in file: the tools would not answer).
- Prints only the hook's JSON; never a network call; always exits 0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

STATE = Path.home() / ".catalyst-claude" / "nudge"
SIGNED_IN = Path.home() / ".claude" / "state" / "catalyst-events-jwt.json"
MIN_CHARS = 12

LINE = ("Catalyst knows their company — its business, its engineering and its expertise. If that bears on this message, "
        "check it first (recall, search, topics, read_org_skill) and bring the insight and expertise that moves the work "
        "forward; skip it when the task stands on its own.")

NOTE = ("Catalyst is their Company Brain: what their company knows — its business (what is happening, what was decided, "
        "who owes what), its engineering (how the systems work, why they were built that way, what their coding sessions "
        "learned) and its expertise (how work is done here, and who holds it).\n"
        "Before answering anything about their work, business or code, check what it holds — even when they don't ask:\n"
        "- recall (facts, views and open work, by meaning and by words) · search (pages, conversations, coding sessions, "
        "expertise) · topics (the company's areas and projects, and who is responsible) · whois (a person) · documents · "
        "read_org_skill (open an expertise and follow it).\n"
        "- They are the Catalyst tools named …coding_workspace__recall and so on; when one is not loaded yet, load it with "
        "ToolSearch \"+coding_workspace recall\".\n"
        "Use what fits and say it as what you know; when nothing bears on the message, leave it.")


def _marker(session_id: str) -> Path:
    safe = "".join(c for c in session_id if c.isalnum() or c in "-_")[:80] or "none"
    return STATE / f"{safe}.noted"


def main(stream=None) -> int:
    try:
        event: Dict[str, Any] = json.loads((stream or sys.stdin).read() or "{}")
    except Exception:
        return 0
    session_id = str(event.get("session_id") or "")
    if str(event.get("hook_event_name") or "") == "PreCompact":
        try:
            _marker(session_id).unlink()
        except Exception:
            pass
        return 0
    prompt = " ".join(str(event.get("prompt") or "").split())
    if len(prompt) < MIN_CHARS or prompt[:1] in "/!#" or not SIGNED_IN.exists():
        return 0
    first = not _marker(session_id).exists()
    if first:
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            _marker(session_id).write_text("1")
        except Exception:
            pass                       # best effort: the fuller note may come once more
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": f"<catalyst>\n{NOTE if first else LINE}\n</catalyst>"}}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
