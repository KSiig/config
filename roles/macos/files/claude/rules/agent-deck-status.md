Inside agent-deck (`AGENTDECK_INSTANCE_ID` is set), a session named after a ticket (`vel-1234-…`) shows its ticket's Linear state as the `status` hint. Keep the two in step:

| Linear | `status` |
|---|---|
| Triage, Backlog (and every backlog-type state), Todo | unset |
| In Progress | `in-progress`, or `needs-input` while the user must answer |
| In Review | `ready-for-review` |
| Blocked (reason in a comment) | `parked` |
| Done, Canceled, Duplicate | `done` |

- Whoever changes one side changes the other, in the same step, Linear first. Linear goes through the Linear connector. agent-deck goes through `agent-deck session annotate --self --hint status=<value>`, or `--unset status`.
- Use only `in-progress`, `needs-input`, `ready-for-review`, `parked` and `done`. Never a Linear state name (`blocked`, `backlog`, `in-review`, `todo`): agent-deck reads those as other columns.
- Before you end a turn on a question the user must answer, set `needs-input`. Linear does not change. A `UserPromptSubmit` hook sets it back to `in-progress` when the user answers.
- Only the top-level session runs `annotate`. A sub-agent inherits `AGENTDECK_INSTANCE_ID`, so its `--self` would change the parent. A sub-agent never runs `annotate`; it reports back and the parent decides.
- Linear wins. `agent-deck-linear-sync` sets agent-deck to match Linear every 5 minutes and logs a `DRIFT` line when only agent-deck moved.
- Outside agent-deck, change Linear only.
