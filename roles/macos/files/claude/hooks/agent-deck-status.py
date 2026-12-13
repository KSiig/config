#!/usr/bin/python3
"""UserPromptSubmit hook: the user answered, so Needs input ends.

In an agent-deck session whose status hint is needs-input, set it back to
in-progress. The agent sets needs-input itself before it ends a turn on a
question; this hook makes sure the status cannot stay there after the user
answers. Rules: ~/.claude/rules/agent-deck-status.md.

Runs on every prompt in every session, so it must never get in the way:
outside agent-deck it does nothing, it never prints to stdout (stdout becomes
prompt context), and it always exits 0. Must stay python3.9-compatible with
full paths (Hammerspoon runs hooks with /usr/bin/python3 and no Homebrew PATH).
"""
import json
import os
import subprocess

DECK = os.path.expanduser("~/.local/bin/agent-deck")


def deck(*args):
    return subprocess.run([DECK, "session", "annotate", "--self", *args],
                          stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=3)


def main():
    if not os.environ.get("AGENTDECK_INSTANCE_ID") or not os.access(DECK, os.X_OK):
        return
    out = deck("--json")
    if out.returncode != 0:
        return
    hints = json.loads(out.stdout).get("hints") or {}
    if hints.get("status") == "needs-input":
        deck("-q", "--hint", "status=in-progress")


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - a hook must never fail the prompt
        pass
