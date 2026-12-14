---
name: batch-review
description: "Review, arrange, approve and merge all of the user's open PRs in one repo. Runs on Fable, once or twice a day, after implement-issue runs on Opus have left PRs open with CI green and the review gate passed. Lists the open PRs with their Linear issues, CI, review gate and stacks; verifies each PR against its issue and hands findings to an Opus sub-agent on the PR's branch; groups PRs by area and proposes which stay separate from main and which become a stack, then waits for the user's OK; posts each PR (each stack layer) in the review channel as a bare link; merges approved PRs one at a time, bottom-up for stacks, watching CI, Flux and any Terraform apply gate before the next; moves each issue to Done. Use when the user runs /batch-review or asks to review, arrange, approve or merge his open PRs. Optional argument: the repo (default velatir/velatir-infrastructure)."
metadata:
  author: KSiig
  harness: claude-code
  triggers:
    - batch review
    - review my PRs
    - merge my PRs
    - arrange my PRs
disable-model-invocation: true
---

# Batch review — verify, arrange, approve and merge open PRs

Run this skill on Fable. The user picks the model. `implement-issue` (on Opus) stops when a PR is open, CI is green and the review gate passed. This skill takes every such PR from there to merged and rolled out.

This is an **orchestration skill**. Fable reads, decides and merges. It does not write feature code. A finding goes to a fresh-context sub-agent; only a small edit (a typo, a PR body line) is done here.

## Invocation

```
/batch-review [<owner>/<repo>]
```

Default repo: `velatir/velatir-infrastructure`. Run from a coordination worktree if the repo's task contract asks for one, so the repo's `AGENTS.md`, `.claude/rules/` and skills load.

Load the repo's ways-of-working skill (any `*-ways-of-working`, else `ways-of-working`) and its PR-review skill (for example `pr-review`). Use the claude.ai Linear connector for Linear and the Slack connector for Slack.

## Shape of the PRs

- **Separate PRs from `main` by default.** A PR stacks only when it needs code from another open PR.
- **One stack per area of the system** (for example the agents cluster, DNS, observability). Never one stack per day, never a stack across areas.
- **A stack is one linear chain, in one repo.** Each layer is its own PR. Required reviews and CODEOWNERS are checked against `main` for every layer, so every layer needs its own approval.
- **Merge is bottom-up.** Merging layer n merges every unmerged layer below it. Merge the bottom layer alone; GitHub then rebases the next layer onto `main` and keeps its approval, also under `require_last_push_approval` (tested 2026-12-14, VEL-4688).
- **Reorder only before approval.** A reorder force-pushes every layer it moves, and the ruleset dismisses their approvals even when a layer's own diff is unchanged (tested 2026-12-14, VEL-4688).
- **One PR or layer per rollout.** Merge one, watch it land, then the next. Unrelated changes never land in one rollout.

## Session status

Inside agent-deck, follow `~/.claude/rules/agent-deck-status.md` for each issue this skill moves. Move Linear first, then the issue's own session: `agent-deck session annotate <session> --hint status=<value>`, where `<session>` is the one named after the issue (`agent-deck list`). If there is none, change Linear only; `agent-deck-linear-sync` follows within 5 minutes.

| When | Linear | `status` |
|---|---|---|
| A PR is open, green and verified, and waits for approval | In Review | `ready-for-review` |
| You merged its PR and its done bar holds (ways-of-working `LINEAR.md` "Done bars") | Done, unless Linear's GitHub integration already moved it | `done` |
| A fix sub-agent works on it | In Progress | `in-progress` |
| It waits on something outside the user (a failed rollout) | Blocked, with the reason in a comment | `parked` |

A sub-agent never runs `annotate`.

## Phase 1 — Inventory

1. `gh pr list --repo <repo> --author @me --state open --json number,url,title,headRefName,baseRefName,isDraft,reviewDecision,body,statusCheckRollup`.
2. For each PR: the Linear issue from the `Linear: VEL-xxxx` line in the body; CI state on the head commit; the review gate state by the PR-review skill (for Aikido: the Deep Review comment closed); approvals on the head commit.
3. Stacks: `gh stack view --json` from a checkout of each stacked branch (`gh stack checkout <pr-url>` in a worktree under `~/Code/workspaces/batch-review/<repo>`). Record each stack's layers, bottom to top.
4. Whether each PR was already posted for approval: search the review channel for its URL.

Skip drafts. A PR with red CI or an open review gate is not ready; give it to a fix sub-agent (Phase 2) or report it.

## Phase 2 — Verify

For each PR, in this order:

1. Re-read its Linear issue, comments and the parent story's acceptance criteria. Do not work from the PR body.
2. Read the diff (`gh pr diff`). Check each claim in the PR body and each completion check in the issue against the repo: the files exist, the names match, the plan output says what the body says.
3. Check the scope: one concern, nothing from another issue, nothing the issue did not ask for.

Findings go to one sub-agent per PR, spawned in one message of parallel `Agent` calls. Pass `model: "opus"` explicitly. Pick the agent type from the repo's `.claude/agents/` (usually `implementation-worker`). The prompt names the PR URL, its branch, a fresh worktree at `~/Code/workspaces/<slug>/<repo>`, the findings with file and line, the Never list from the repo's `AGENTS.md` (at least: never `terraform apply` or `destroy`, not even on a throwaway root; no push to `main`; no secrets in a diff), and the rule: run the repo's PR-review loop until CI is green and the review gate passed on the new head. Do not merge. Never run `agent-deck session annotate`.

A fix to a PR that already has an approval removes it. Ask the user before you fix an approved PR, unless the finding is a defect that must not merge.

Wait for the notifications. Do not poll.

## Phase 3 — Arrange

1. Group the PRs by the area of the system they touch (from the paths and the issue).
2. Find real dependencies: a PR uses a file, a resource, an output or a variable that only another open PR adds. Same area is not a dependency.
3. Propose the arrangement:
   - PRs with no dependency stay separate, from `main`.
   - Dependent PRs in one area form one stack. Put the safest, most independent change at the bottom, so it merges first.
   - An existing stack keeps its order when any layer has an approval. Reorder only layers with no approval yet.
   - A dependency across areas or repos is not a stack. Report it; the dependent PR waits for the other to merge.
4. Show the proposal to the user as one short table: PR, issue, area, separate or stack layer n, and what changes. **Wait for the user's OK before you change any stack.** Set this session to `needs-input` while you wait, if it runs inside agent-deck.
5. Apply it with non-interactive commands. Never `gh stack modify`; it is an interactive TUI.
   - Make or extend a stack: `gh stack link <PR URLs, bottom to top>`. It adds layers and never removes one.
   - Reorder: `gh stack unstack <stack number>`, rebase each branch onto its new parent (`git rebase --onto <new parent> <old parent> <branch>`) and push with `--force-with-lease`, change each PR's base (`gh pr edit --base`), then `gh stack link <PR URLs, bottom to top>`. Tested 2026-12-14: the stack comes back under a new stack number, and every moved layer loses its approval.
   - Move a PR out of a stack: unstack, rebase it onto `main`, change its base to `main`, then link the rest again.
   - After a rebase, the PR-review loop runs again. Do not ask for approval until CI and the review gate are green on the new head.

## Phase 4 — Ask for approval

Post each ready PR's URL in the repo's review channel (default: Slack `#engineering-reviews`). For a stack, post every layer's URL: each layer needs its own approval. Find the channel with the Slack connector and read its topic and description first. If they give a rule, that rule wins. Without one, the channel rule is:

- One new message in the channel for each link.
- The message is the bare URL. No summary, no plan results, no mention, no sign-off.
- Never a reply in a thread.
- The connector cannot edit or delete a sent message. Check the URL before you send it.

Post a PR one time. Post it again only when a new commit removed an approval it already had. A PR found in the channel in Phase 1 is not posted again.

Move each posted PR's issue to In Review if it is not there ("Session status").

## Phase 5 — Merge and watch, one at a time

Merge the PRs that already have an approval first. Then watch the rest: check every 5 minutes with one background command that stops by itself when a PR meets the merge bar, or 4 hours after the last post. Do not sleep in the foreground. When the time ends, stop: do not post again and do not message the reviewers. The report says who each PR waits for.

While you wait:

- A failed check: read its log. Run the job again one time if the failure is not from the change (a runner or API error). If it is from the change, give it to an Opus sub-agent on the same branch.
- A change request or a review comment: give it to an Opus sub-agent on the same branch. The new commit needs the review gate and the approval again.
- A conflict with the base: merge the base into the branch. If the conflict needs a decision about the code, stop and report.

### The merge bar

Check all of it immediately before each merge:

- The PR is open and its base is the branch it targets (`main`, a project branch, or for a stack, the bottom layer's base).
- A human other than the author approved the head commit, and the review decision is approved. An approval from a bot or from the AI that wrote the change does not count (ways-of-working `BRANCHING.md` "Review tiers").
- Every required check is green on the head commit, and the repo's review gate passed on it.
- The previous merge has finished its rollout (below).

Merge with the method ways-of-working gives for that level (`BRANCHING.md` "The rule"), with `gh pr merge <url>` for a PR outside a stack. Delete the branch. Never go around branch protection: no admin merge, no dismissed review, no approval of your own.

### Stacks

Merge the bottom unmerged layer alone: `gh stack merge <bottom PR number> --yes --<method>`, run from a checkout of the repo. `gh pr merge` refuses a stacked PR ("must be merged using the asynchronous merge REST API"). `gh stack merge` merges every layer up to the PR you name, so always name the bottom unmerged layer, never a higher one, and never run it without a number: with `--yes` and no number it merges the whole stack. PR and stack numbers share one sequence in a repo, so a PR number cannot hit a stack.

After each merge, GitHub rebases the next layer onto `main`. Before you merge it, confirm it kept its approval on the new head commit. If it lost it, post its URL again (the one case for a second post) and wait.

### After each merge

Watch what the merge starts until it finishes, before the next merge:

- The CI run on the base branch.
- Flux reconciliation of the changed paths (`flux get kustomizations`; read only, never `flux reconcile`).
- A Terraform plan and its approval gate, if the change touches Terraform. Read the plan artifact. If the apply waits on a human approval (an approval issue or an environment gate), post its URL by the channel rule and wait with the same 5-minute check and 4-hour limit. You cannot approve it yourself. Never run `terraform apply` or `destroy`.

Then do the completion checks the issue names, and move the issue to Done where its done bar allows ("Session status").

A failure after the merge is not yours to repair alone: do not revert and do not push a fix to the base branch. Stop merging, move the issue to Blocked with the reason, and report the failed step with its log.

## Phase 6 — Report

Report once, at the end: every PR is merged, waits for a named person, or is stopped with a reason.

```
## Batch review — <repo> — <n> merged · <w> waiting · <s> stopped

| PR | Issue | Area | Shape | State |
|---|---|---|---|---|
| <url> | <VEL-id> | <area> | separate / stack <name> layer <n> | merged, rolled out / waits for approval, posted <time> / fix in progress / stopped: <reason> |

### Waits on
- You: <decisions, approvals of Ask-tier work, failures to look at>
- <reviewer or team>: <PRs posted, with time>

### Notes
- <findings fixed and by which sub-agent, findings left and why, rollout results>
```

Open with what needs the user. Leave out an empty section. Do not report part-way.

## Constraints

- **Never write feature code on Fable.** Findings go to an Opus sub-agent with an explicit `model`.
- **Never change a stack before the user's OK**, and never reorder a layer that has an approval.
- **Never merge without the bar**, and never more than one PR or layer per rollout.
- **`gh stack merge` only with the bottom unmerged layer's PR number. Never `gh stack modify`.**
- **Review requests follow the channel rule.** One bare link per message, no text, no thread reply, no second post unless an approval was lost.
- **Follow the Never list in the repo's `AGENTS.md`.** No `terraform apply` or `destroy`, no push to `main`, no revert, no secrets in a diff.
- **Linear first, then agent-deck.** A sub-agent never runs `annotate`.

## Anti-patterns

- **Stacking unrelated PRs** to merge them together, or one stack per day.
- **Merging the next PR before the last rollout finished.**
- **Posting a stack once.** Every layer is its own approval.
- **Trusting the PR body.** Re-read the issue and check the diff against the repo.
- **Writing prose in the review channel, replying in a thread, or posting the same PR twice.**
