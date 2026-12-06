#!/usr/bin/env python3
"""Ask an idle session to save its context shortly before its prompt cache expires.

Claude Code caches the conversation prompt for 1 hour after the last request
(5 minutes in usage overage). Once that is gone, the next turn re-reads the
whole context at full price, and a fresh session (/continue-from) is usually
the cheaper way on. This hook makes sure a fresh session has something to
continue from.

  idle-persist.py arm     Stop hook. Starts a timer for this session (replacing
                          any earlier one), unless the turn that just ended was
                          the save turn itself, so it fires once per idle spell.
  idle-persist.py fire …  The timer. After IDLE_PERSIST_MINUTES (default 50)
                          with no new transcript writes, it sends the save
                          prompt to the session through agent-deck.

Only agent-deck sessions that are idle or waiting get the prompt. Sessions
outside agent-deck are skipped. `touch ~/.claude/.no-idle-persist` turns it off.
Log: ~/.claude/idle-persist/log.
"""
import json
import os
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
STATE = os.path.join(HOME, ".claude", "idle-persist")
LOG = os.path.join(STATE, "log")
OFF = os.path.join(HOME, ".claude", ".no-idle-persist")
AGENT_DECK = os.path.join(HOME, ".local", "bin", "agent-deck")
MARKER = "[idle-persist]"
PROMPT = (
    f"{MARKER} This session has been idle for about {{minutes}} minutes, and its prompt cache "
    "expires in about 10. Save what a fresh session would need to carry on without me: the "
    "state of the work, decisions made and why, open questions and the next step. Put it where "
    "this work already lives: a comment on the Linear issue(s), the task's notes file or folder, "
    "or memory for lasting preferences. Do not start new work or change code. Reply in one line "
    "saying where you saved it, or that there was nothing worth saving."
)


def log(msg):
    os.makedirs(STATE, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")


def last_user_text(transcript):
    """Text of the last real user prompt in the transcript, or ""."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400_000))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "user" or r.get("isMeta"):
            continue
        content = (r.get("message") or {}).get("content")
        if isinstance(content, str):
            return content
        texts = [c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text"]
        if texts:
            return "\n".join(texts)
    return ""


def pid_file(session_id):
    return os.path.join(STATE, session_id + ".pid")


def cancel(session_id):
    try:
        pid = int(open(pid_file(session_id)).read().strip())
        os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        pass


def arm():
    if os.path.exists(OFF):
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    session_id, transcript = data.get("session_id"), data.get("transcript_path")
    if not session_id or not transcript or data.get("stop_hook_active"):
        return
    cancel(session_id)
    if MARKER in last_user_text(transcript):
        log(f"{session_id[:8]} save turn ended; not re-arming")
        return
    os.makedirs(STATE, exist_ok=True)
    proc = subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "fire", session_id, transcript],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    with open(pid_file(session_id), "w") as f:
        f.write(str(proc.pid))


def find_agent_deck_session(session_id):
    try:
        out = subprocess.run([AGENT_DECK, "list", "--json"], capture_output=True, text=True, timeout=30).stdout
        sessions = json.loads(out)
    except Exception:
        return None
    if isinstance(sessions, dict):
        sessions = sessions.get("sessions", [])
    for s in sessions:
        if s.get("claude_session_id") == session_id or session_id in (s.get("transcript_ids") or []):
            return s
    return None


def fire(session_id, transcript):
    minutes = int(os.environ.get("IDLE_PERSIST_MINUTES", "50"))
    try:
        armed_mtime = os.path.getmtime(transcript)
    except OSError:
        return
    time.sleep(minutes * 60)
    try:
        if os.path.exists(OFF) or os.path.getmtime(transcript) != armed_mtime:
            return  # turned off, or the session was used since
        s = find_agent_deck_session(session_id)
        if not s:
            log(f"{session_id[:8]} not an agent-deck session; skipped")
            return
        if s.get("status") not in ("idle", "waiting"):
            log(f"{session_id[:8]} {s.get('title')} is {s.get('status')}; skipped")
            return
        result = subprocess.run(
            [AGENT_DECK, "session", "send", s["id"], PROMPT.format(minutes=minutes)],
            capture_output=True, text=True, timeout=120,
        )
        log(f"{session_id[:8]} {s.get('title')}: sent save prompt (exit {result.returncode})")
    finally:
        try:
            if open(pid_file(session_id)).read().strip() == str(os.getpid()):
                os.remove(pid_file(session_id))
        except OSError:
            pass


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "arm":
        arm()
    elif len(sys.argv) >= 4 and sys.argv[1] == "fire":
        fire(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
