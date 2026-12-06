#!/usr/bin/env python3
"""Find another Claude Code session and print what it was doing.

Usage: continue_from.py <target> [--max-chars N]

<target> is one of:
  1, "window 1", w1        a window of the current tmux session
  mysess:2                 a window of another tmux session
  %588                     a tmux pane id
  rules-audit, 2748fc1d-…  an agent-deck session title or id
  <uuid>                   a Claude session id
  /path/to/x.jsonl         a transcript file

Prints the session's cwd and transcript path, the latest compaction summary
(if any), the files it wrote or edited, and the conversation after that
summary (user messages and assistant text, no tool output), tail-truncated.
Read-only: it never touches the other session.
"""
import glob
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, ".claude", "projects")
SESSIONS = os.path.join(HOME, ".claude", "sessions")


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception:
        return ""


def transcript_for_id(session_id):
    hits = glob.glob(os.path.join(PROJECTS, "*", session_id + ".jsonl"))
    return max(hits, key=os.path.getmtime) if hits else None


def panes_for_tmux_target(target):
    out = run(["tmux", "list-panes", "-t", target, "-F", "#{pane_id}"])
    return [p for p in out.splitlines() if p.startswith("%")]


def session_for_panes(pane_ids):
    """Match ~/.claude/sessions/<pid>.json by its "tmux" field ("sess:@win.%pane")."""
    best = None
    for path in glob.glob(os.path.join(SESSIONS, "*.json")):
        try:
            d = json.load(open(path))
        except Exception:
            continue
        pane = str(d.get("tmux", "")).rsplit(".", 1)[-1]
        if pane in pane_ids and (best is None or d.get("updatedAt", 0) > best.get("updatedAt", 0)):
            best = d
    return best


def resolve(target):
    t = target.strip()
    if t.endswith(".jsonl") and os.path.exists(os.path.expanduser(t)):
        return os.path.expanduser(t)
    if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", t):
        found = transcript_for_id(t)
        if found:
            return found
    m = re.fullmatch(r"(?:window\s*|w)?(\d+)", t, re.I)
    tmux_target = ":" + m.group(1) if m else (t if (":" in t or t.startswith("%")) else None)
    if tmux_target:
        panes = [tmux_target] if tmux_target.startswith("%") else panes_for_tmux_target(tmux_target)
        d = session_for_panes(panes)
        if d:
            found = transcript_for_id(d["sessionId"])
            if found:
                return found
    # agent-deck title or id
    out = run(["agent-deck", "session", "show", t, "--json"])
    if out:
        try:
            d = json.loads(out)
            if d.get("transcript_path") and os.path.exists(d["transcript_path"]):
                return d["transcript_path"]
            for sid in d.get("transcript_ids") or []:
                found = transcript_for_id(sid)
                if found:
                    return found
        except Exception:
            pass
    return None


def text_of(content):
    if isinstance(content, str):
        return content
    parts = []
    for c in content or []:
        if isinstance(c, dict) and c.get("type") == "text":
            parts.append(c.get("text", ""))
    return "\n".join(parts)


def main():
    args = sys.argv[1:]
    max_chars = 40000
    if "--max-chars" in args:
        i = args.index("--max-chars")
        max_chars = int(args[i + 1])
        del args[i:i + 2]
    if not args:
        sys.exit(__doc__)
    path = resolve(" ".join(args))
    if not path:
        sys.exit(f"No Claude session found for {' '.join(args)!r}. Try a tmux pane id (%N), "
                 "an agent-deck title, or a session id.")

    rows = []
    for line in open(path, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except Exception:
            pass

    cwd = next((r.get("cwd") for r in reversed(rows) if r.get("cwd")), "?")
    summary, start = None, 0
    for i, r in enumerate(rows):
        if r.get("isCompactSummary"):
            summary, start = text_of(r.get("message", {}).get("content")), i + 1

    touched, convo = [], []
    for r in rows[start:]:
        msg = r.get("message") or {}
        if r.get("type") == "user" and not r.get("isMeta") and not r.get("isCompactSummary"):
            txt = text_of(msg.get("content")).strip()
            if txt and not txt.startswith("<"):
                convo.append("USER: " + txt)
        elif r.get("type") == "assistant":
            for c in msg.get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "text" and c.get("text", "").strip():
                    convo.append("CLAUDE: " + c["text"].strip())
                elif c.get("type") == "tool_use" and c.get("name") in ("Write", "Edit", "NotebookEdit"):
                    fp = (c.get("input") or {}).get("file_path")
                    if fp and fp not in touched:
                        touched.append(fp)

    body = "\n\n".join(convo)
    if len(body) > max_chars:
        body = "[… earlier conversation cut …]\n" + body[-max_chars:]

    print(f"TRANSCRIPT: {path}\nCWD: {cwd}\nLAST WRITE: {run(['date', '-r', path])}\n")
    if summary:
        print("=== LATEST COMPACTION SUMMARY ===\n" + summary[:20000] + "\n")
    if touched:
        print("=== FILES WRITTEN OR EDITED (since that summary) ===\n" + "\n".join(touched) + "\n")
    print("=== CONVERSATION (since that summary) ===\n" + body)


if __name__ == "__main__":
    main()
