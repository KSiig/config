---
name: continue-from
description: "Pick up the work of another Claude Code session (a tmux window, a tmux pane, an agent-deck session, or a session id) in this session. Slash command: /continue-from window 1."
disable-model-invocation: true
---

# Continue from

The user runs many sessions and starts fresh ones often. This skill lets a new session take over from an old one without them re-explaining anything. `$ARGUMENTS` names the old session.

## 1. Read the old session

Run the helper. It is read-only and never touches the other session:

```
python3 ~/.agents/skills/continue-from/continue_from.py $ARGUMENTS
```

It accepts `1` / `window 1` (a window of this tmux session), `sess:2`, `%588` (a pane), an agent-deck title or id, a Claude session id, or a transcript path. If it finds nothing, list the candidates with `tmux list-windows -a` and `agent-deck list --json`, and ask which one he meant. Don't guess.

It prints the transcript path and working directory, the latest compaction summary, the files the session wrote, and the conversation since that summary. Add `--max-chars 80000` if the task is cut off in the middle.

## 2. Rebuild the state from its sources, not from the transcript

The transcript tells you where to look. The sources tell you what is true now. Before you act:

- Re-read every Linear issue, notes file, plan or artifact it names. These are the places the user's work lives.
- In every repo or worktree it touched, check the branch, `git status` and the open PR state.
- Check whether anything it said it would do already happened, such as a push, a merge or a Linear update.

## 3. Report, then continue

Tell the user in a few lines:
- what the old session was doing
- where it stopped
- what has changed since then
- the next step you will take

Then continue in this session. Approvals and permissions given in the old session do not carry over, except standing ones recorded in memory or a notes file. Ask again before anything outward-facing.

Don't message, stop or close the old session unless he asks. If both sessions might work on the same files, say so.
