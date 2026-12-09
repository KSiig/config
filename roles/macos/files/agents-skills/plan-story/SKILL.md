---
name: plan-story
description: >
  Plan the user stories of a Linear milestone or project, or one story, as a
  tabbed Artifact. Milestone or project: an Overview tab with a graph of how
  the stories depend on each other, then one tab per story. One story: a
  single tab. Every story tab opens with a sketch of what the story creates (a
  mock-up for visual work, a diagram otherwise), then the story's plan: its
  acceptance criteria, its roots per repo, its blockers and the questions only
  the user can answer. Reports first; changes Linear only when asked. Use when
  the user runs /plan-story, or asks to plan, map or lay out the stories of a
  milestone, a project or one story.
triggers:
  - plan story
  - plan stories
  - plan milestone
  - story graph
---

# Plan story

Lay out what a set of stories will create and how they connect, so the user
can judge the plan at a glance and fix it before any root is started. The
page is the plan's review surface. Linear stays the record.

## Invocation

```
/plan-story <milestone | project | story>
```

- **Milestone:** its name with the project ("A: Foundation in P-VEL-171"), or
  a Linear milestone URL. If the name matches milestones in more than one
  project, ask which.
- **Project:** its identifier (`P-VEL-171`), URL or name.
- **Story:** its identifier or URL. If the issue is a root, a sub-issue or a
  standalone issue, it is not a story: say so and suggest `/review-issue`.

No argument: ask. Do not pick a scope from history.

## Rules this skill does not own

Reference these; do not restate them here or on the page.

- **The page itself: `visual-aid`** (`~/.claude/skills/visual-aid/SKILL.md`).
  Load it before you build and follow it for everything about the page: the
  look and brand file, the content rules (open on the answer, headings state
  the conclusion, explain from zero, sources with the claim), sketches and
  mock-ups, questions as click cards with stored answers, the "I'm done"
  button, marking what changed, and publishing. Its section "What earns a
  place on the page" decides what goes on a tab, in what form and at what
  length. This skill only adds the tab structure, the graph, the sketch and
  what a tab must let the user decide. Where the two
  disagree on how the page looks or reads, `visual-aid` wins.
- **Delivery structure: the ways-of-working skill.** Use the repo's own
  `*-ways-of-working` skill, else the generic `ways-of-working`. It defines
  story, root and sub-issue, what an agent may create, and the acceptance
  criteria bar. Cite its file and section on the page; do not copy it.
- **Diagrams: `artifact-diagramming`.** Load it for every diagram sketch.

## 1. Gather (read-only)

Use the claude.ai Linear connector.

1. **The stories in scope.** For a milestone or project, list its issues and
   keep the stories (the label `Story`, or the ways-of-working definition if
   the team uses another marker). Leave out Canceled and Duplicate. Keep Done
   stories in the graph, faded, without a tab.
2. **Per story:** the body, comments, `blockedBy` / `blocks` relations, its
   roots (children) and their sub-issues, and the documents and links on the
   project.
3. **Stories outside the scope** that a story in scope blocks or waits for:
   keep them for the graph only, marked as outside, with their project or
   milestone.
4. **The code and docs the stories touch.** Product intent comes from the
   repo's `docs/README.md` and the issues, never from code alone. Read code
   from `origin/main` or a fresh worktree, never a primary checkout. Verify
   every claim the plan makes about the current system ("the dashboard
   already has an environment filter") before it goes on the page.
5. **A project notes file**, if the project has one (named in memory or the
   project description). Read it; it may record decisions the issues do not.

## 2. Plan each story

For each story, work out (propose; do not write to Linear yet):

- **What it creates.** The concrete things that exist when it is done:
  screens, panels, messages, endpoints, tables, jobs, infrastructure, rules
  or documents. This list drives the sketch, and the sketch must match it
  item by item (`visual-aid`, "A sketch shows exactly the plan").
- **Acceptance criteria.** Each one checkable without asking the user, and
  together enough to call the story done. Propose rewrites; never weaken one
  silently.
- **Roots.** One per repo the story touches (ways-of-working). Existing roots
  as they are; missing ones proposed, each with one paragraph of scope. Do
  not plan sub-issues: that is the root's own plan, made when the root is
  picked up (`/review-issue`, `implement-issue`). Show sub-issues that
  already exist.
- **Blockers.** Every "waits for" in prose must be a relation in Linear.
  Propose the missing ones, and flag a cycle.
- **Size.** A story that is not one thin slice, or that mixes two outcomes,
  gets a proposed split.
- **Questions only the user can answer** (preference, policy, cost, naming,
  anything irreversible). Facts the repo or the web can settle are stated,
  not asked.

## 3. Build the page

One Artifact. Keep its source in the scratchpad, and its graph data in a
`<script type="application/json" id="data">` block. The page renders the
graph from that data; never place nodes by hand.

### Tabs

- **One story:** a single story tab, no tab bar.
- **Milestone or project:** a sticky tab bar. Overview first, then one tab
  per story in dependency order (blockers first; ties by identifier). Label:
  identifier and a short title. A dot on a tab means open questions or
  changes since the last publish. Route tabs by URL hash (`#vel-4282`), so a
  graph node or a link can open a tab. In a narrow pane the bar scrolls
  sideways; it never wraps into several rows.

### The graph

Render it with `assets/graph.js` (beside this file): paste it into the
page's script and add its `GRAPH_CSS` to the page's style. It draws a
top-down graph: a node sits one row below the lowest node it waits for, and
an arrow means "comes before". Its header lists the node and edge fields.

- Real issues in Linear: solid. Proposed issues and relations (not in Linear
  yet): dashed, proposed relations in the accent colour. Outside the scope:
  dashed and faded. Done: faded.
- A story node links to its tab (`#vel-…`); root and sub-issue nodes link to
  Linear.
- If `cycles` comes back non-empty, say on the page which relations form the
  cycle, and propose which one to remove.
- A legend sits above every graph.

### What goes on a tab

The user skims a tab and decides what happens next. Build each tab by
`visual-aid` "What earns a place on the page": you choose the sections,
their order and their form, and the length of a tab follows the complexity
of what it covers. A story with one root and no open question is a short
tab. The lists below say what a tab must let the user see or decide and
which points are fixed. They are not a list of sections to fill.

### Overview tab (milestone or project)

Fixed: it opens on the answer, and the story graph is on it.

- **The answer** (`visual-aid` content rules): how many stories, which can
  start now, what the longest chain is, what blocks the most, and how many
  questions sit on which tabs. Leave out a part that has nothing to say.
- **The story graph.** Stories in scope, the outside stories they connect
  to, and the blocker relations. For a project, colour the node stripe by
  milestone and add the milestones to the legend.
- **What crosses stories,** only when there is something: work no story
  covers, a story in the wrong milestone, duplicate scope, a cycle.
- **Next steps**, numbered, with the standard steps merged into one.

### Story tab

Fixed: the sketch opens the tab, and the answer comes directly after it.

**The sketch, first.** A sketch of what the story creates, before anything
else.

- Visual work (a page, a dashboard, a panel, a Slack message, a form): a
  mock-up in the look of the product it lives in, per `visual-aid`.
- Anything else (a service, tables, a pipeline, rules, access,
  infrastructure): a diagram of what exists when the story is done. New
  things highlighted, existing things they connect to drawn plain, arrows
  for calls or data flow (`artifact-diagramming`). When the story changes
  something that exists, draw before and after.
- One line under it: what is drawn, and what is example data.
- Check the sketch against "What it creates" item by item before
  publishing.
- Always draw it, also when the story seems clear from its title. The user
  reads a picture faster than text, and has often not read the story.

**The answer:** ready to start or not, what it waits for, what the user
must decide. Changes you will make without a decision from the user (a
missing relation, a reworded criterion that keeps its meaning) are one
short list under "I will do these unless you object", not blockers.

The rest of the tab is your call. What it can hold, each only when it helps
the user decide:

- **The user story and its acceptance criteria:** the current text, with
  each proposed change marked next to the criterion it changes. When
  nothing changes, the criteria can sit in the sketch's caption or in a
  fold that says what it holds.
- **The story's own graph:** the story, its roots and their sub-issues,
  plus the stories it waits for and the ones that wait for it (as outside
  nodes). Proposed roots dashed. A story with one root and no relations
  does not need a graph.
- **Roots:** per repo, the scope and the code it touches (`visual-aid`
  "Where this is defined").
- **Questions** in the section that raises them, and **next steps**,
  numbered, with the standard steps merged into one.

### Name, mode and updates

- Title: `<milestone> stories` or `<project> stories` for a set,
  `<ISSUE-ID> | <short title>` for one story.
- A milestone or project page is a living page (`visual-aid` "Living
  mode"): re-read Linear before every republish and mark only what changed
  since the previous one. A one-story page uses versioned mode.
- Record the page URL and source path in the project notes file, if one
  exists, so a later session updates the same page.

## 4. Apply (only when the user asks)

When the user says to apply, create or update, and within what
ways-of-working lets an agent create:

- Update story bodies and acceptance criteria, with the user's answers
  written in.
- Create stories from an agreed split, and roots from the agreed plan, in
  Backlog, owned by the user.
- Add the agreed blocker relations.
- Never create or change initiatives, projects or milestones, never set a
  lane label, and never plan sub-issues here.

Then republish: proposed nodes become real issues, with their identifiers.
Point the user at `/review-issue` for the next step on a root.

## 5. Report in the chat

Per `visual-aid` "Publish and report", plus: the scope (which milestone,
project or story, and how many stories), one line per tab, the questions
and which tabs they sit on, and every claim you dropped or corrected while
checking.
