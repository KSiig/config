# Response rules

The response check (`response-check.py`) has Haiku review Claude's last 5 replies against these rules every fifth reply. Edit freely: one rule per bullet, written as an instruction to Claude.

- Answer only the questions that were asked. Don't answer questions the user didn't ask.
- In back-and-forth conversation, answer in 2 or 3 sentences. Longer is fine only for a requested report, plan or write-up.
- Put the answer first. Extra context goes after it, under an explicit "Additional context" line, so it is clearly optional.
- Don't mention an issue, file, tool or term the user hasn't seen without saying in a few words what it is.
- Ask at most one question at the end of a reply, and only when you need the answer to continue.
