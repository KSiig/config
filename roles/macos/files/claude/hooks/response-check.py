#!/usr/bin/env python3
"""Have Haiku check Claude's replies against response-rules.md every fifth reply.

  stop    Stop hook. Counts replies per session; on every fifth it starts the
          check in the background and returns at once.
  run     The background check: sends the last 5 exchanges and the rules to
          Haiku, and saves its advice for the session (nothing when all is well).
  prompt  UserPromptSubmit hook. Adds saved advice to the context once, then
          deletes it.

Must stay Python 3.9 compatible: hooks may run under /usr/bin/python3.
"""
import json
import os
import subprocess
import sys

EVERY = 5
HOOKS = os.path.dirname(os.path.realpath(__file__))
RULES = os.path.join(HOOKS, "response-rules.md")
STATE = os.path.expanduser("~/.claude/state/response-check")
CHILD_ENV = "RESPONSE_CHECK_CHILD"
CLAUDE = "/opt/homebrew/bin/claude"


def state_path(session, suffix):
    safe = "".join(c for c in session if c.isalnum() or c in "-_")
    return os.path.join(STATE, safe + suffix)


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(
        x.get("text", "") for x in content or [] if isinstance(x, dict) and x.get("type") == "text"
    )


def exchanges(transcript, count):
    """The last `count` (user prompt, final assistant reply) pairs of the main thread."""
    pairs = []
    for line in open(transcript, errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("isSidechain") or d.get("isMeta"):
            continue
        text = text_of(d.get("message", {}).get("content")).strip()
        if not text:
            continue
        if d.get("type") == "user":
            if text.startswith(("<task-notification", "<system-reminder", "<local-command")):
                continue
            pairs.append([text, ""])
        elif d.get("type") == "assistant" and pairs:
            pairs[-1][1] = text  # the last text block before the next prompt is the reply
    return [p for p in pairs if p[1]][-count:]


def on_stop(event):
    if os.environ.get(CHILD_ENV):
        return
    session, transcript = event.get("session_id"), event.get("transcript_path")
    if not session or not transcript:
        return
    os.makedirs(STATE, exist_ok=True)
    counter = state_path(session, ".count")
    try:
        n = int(open(counter).read().strip() or 0) + 1
    except (OSError, ValueError):
        n = 1
    with open(counter, "w") as f:
        f.write(str(n))
    if n % EVERY:
        return
    subprocess.Popen(
        [sys.executable, os.path.realpath(__file__), "run", session, transcript],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=open(state_path(session, ".err"), "a"),
        start_new_session=True,
    )


def run_check(session, transcript):
    pairs = exchanges(transcript, EVERY)
    if not pairs:
        return
    rules = open(RULES).read()
    convo = "\n\n".join(
        "### Exchange %d\nUSER:\n%s\n\nASSISTANT:\n%s" % (i + 1, u[:3000], a[:6000])
        for i, (u, a) in enumerate(pairs)
    )
    prompt = (
        "You review how an AI assistant replies to its user. Below are the user's rules "
        "for replies, then the last %d exchanges.\n\n%s\n\n%s\n\n"
        "Check each assistant reply against each rule. If the replies follow the rules, "
        "answer with exactly: OK\n"
        "Otherwise answer with at most 3 short instructions to the assistant for its next "
        "replies, one per line, each starting with '- '. Each names the rule it enforces "
        "and gives one concrete example from the replies. No preamble."
        % (len(pairs), rules, convo)
    )
    env = dict(os.environ, **{CHILD_ENV: "1"})
    result = subprocess.run(
        [
            CLAUDE, "-p", "--model", "haiku", "--no-session-persistence",
            "--settings", json.dumps({"disableAllHooks": True}),
            "--tools", "",
        ],
        input=prompt, capture_output=True, text=True, timeout=180, env=env,
    )
    advice = result.stdout.strip()
    if result.returncode != 0 or not advice or advice.upper().startswith("OK"):
        return
    os.makedirs(STATE, exist_ok=True)
    with open(state_path(session, ".advice"), "w") as f:
        f.write(advice)


def on_prompt(event):
    session = event.get("session_id")
    if not session or os.environ.get(CHILD_ENV):
        return
    path = state_path(session, ".advice")
    try:
        advice = open(path).read().strip()
        os.remove(path)
    except OSError:
        return
    if advice:
        context = (
            "Response check: Haiku reviewed your last %d replies against the user's response "
            "rules (~/.claude/hooks/response-rules.md). Adjust how you reply from now on:\n%s"
            % (EVERY, advice)
        )
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit", "additionalContext": context}}))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "run":
        run_check(sys.argv[2], sys.argv[3])
        return
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if mode == "stop":
        on_stop(event)
    elif mode == "prompt":
        on_prompt(event)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a broken check must never block a reply or a prompt
        print("response-check: %s" % e, file=sys.stderr)
