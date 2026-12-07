---
name: visual-aid
description: >
  Turn an explanation, investigation, decision, plan or issue review into a
  published Artifact the user can skim, comment on and answer questions in.
  Numbers on it come from real, freshly pulled metrics or the repo. Bare
  invocation (/visual-aid with no text) visualises Claude's latest reply in
  this conversation; with text, the text says what the page should be about.
  Use when the user says "visual aid", "visual explainer", "make an artifact
  of that", "convert your last message into an artifact", "with direct
  metrics", or asks for options, a plan or a review as a page. Slash command:
  /visual-aid.
---

# Visual aid

Build a page that a reader can skim and understand without the chat next to it. Every number on it comes from data you queried, not from memory or rounded recollection. Not every page needs a chart: decision pages, plans and issue reviews are just as common as metric explainers.

## 1. Decide what the page is about

- **No arguments:** the subject is your most recent substantive reply in this conversation (skip short acks and tool chatter). Follow its order and its claims. If there is no such reply, ask what to visualise and stop.
- **With arguments:** the arguments name the subject, the scope, or the question. They win over the latest reply. Use the conversation as background only.

Before you build, write down for yourself: the questions the page answers, and each claim it makes. Each claim needs a number or a source behind it.

## 2. Get direct metrics and check the history

"Direct metrics" means numbers pulled now, for this page, from the source of truth:

- App and infra telemetry (traces, logs, metrics): the project's telemetry and monitoring tools. Filter by environment, and state which one.
- Config, limits, alert rules: the repo file itself (cite path and line).
- Product data: a database helper or an API, read-only.

If the project's brand file (see "Look") lists its own sources, use those.

Rules:

- Pull series, not just totals, when a chart would show a trend, a threshold crossing or a burst. Save raw results to the scratchpad and build chart data from those files with a script; do not transcribe numbers by hand.
- Check every claim on the page against the data before publishing. Drop or correct a claim the data contradicts, and say so in the reply. Do not put a claim on the page that you have not checked ("nothing slowed down" needs a latency query).
- Anchor the mechanism on one real, timestamped example from the data (e.g. "18:25 memory crosses 85% → 18:45 alert fires → 18:56 pod OOMKilled").
- State the time range and environment the numbers cover.

**Check prior work before recommending a change.** Before the page recommends changing or reverting a setting (a resource request, a limit, an autoscaling rule, a connection cap), find out why it has its current value: `git log -L` or blame on the line, the PR that set it, and the Linear issue behind that PR. Also look for earlier investigations of the same topic (the user's task-context folders, Linear issues and documents, earlier artifacts). Put what you found on the page ("raised to 500m in PR #412 because …"). If you found no reason, say so ("no reason recorded; ask before lowering"). Never treat a current setting as deliberate, or as arbitrary, without checking.

## 3. Build the page

Call `Artifact` with `action: "quickstart"`, `intent: "other"` first, and follow what it returns (artifact-design / dataviz guidance, Data type if it suggests one). Then apply these on top.

### Content rules (from the user's feedback)

- **No title card.** Open on the answer: short answers to the questions asked (is it broken, who is affected, why, what to do).
- **Headings state the conclusion** ("Bursts stop at the pooler"), not the topic ("Connection counts").
- **A sketch shows exactly the plan.** A sketch or mock-up of something to be built never shows a thing that is not in the plan, and never leaves out a thing that is in the plan. Before publishing, check the sketch against the plan item by item: every planned section, panel, column and control is drawn where it will sit, and nothing drawn is unplanned. If the plan changes, the sketch changes in the same update.
- **A mock-up of a thing inside an existing product uses that product's look** (a Grafana dashboard looks like Grafana, a Linear view like Linear), not the brand file. Ask for a screenshot or HAR file if you do not have a reference. The brand file still styles the page around the mock-up.
- **Every number explains itself:** short label, big value, a context line under it ("was 1,229 MiB", "below the 5% alert line"). A number that needs a caption elsewhere is wrong.
- **No small grey text:** no spaced-caps eyebrows, no page numbers, no source footers. Chart labels 14px in the text colour.
- **Sources sit with the claim.** For a claim about config or code ("the replica allows 4 connections per copy"), add a `<details>` under it, "Where this is defined", with the path and line at body size. Telemetry sources, time ranges and queries also go in the chat reply.
- **Explain from zero.** Do not assume the user remembers how an alert is configured, how a flow works, or what an endpoint is. Walk the flow in plain steps first, then place the problem on it. Plain names first (what a person experiences); internal codes and paths only after, never instead. Define every term ("the last 5 minutes the alert looks back over", not "window").
- **Nothing appears from nowhere.** A recommendation, next step or table row may only rely on things the page has already explained. If the fix is "read from the rollup tables", the page has a section on what those tables are.
- End with next steps, if the explanation leads to actions. Number them, so the user can say "make an issue for next step 2".

- **Long or living pages:** overview first (skimmable, as above), deep dive second. A page you keep updating shows an "Updated <time>" line and its metrics are re-pulled on each update.
- **Voice:** British spelling, sentence case, digits for weighty numbers. No em dashes, exclamation marks, emoji, buzzwords or superlatives.

### Recommendations and options

The user's most common correction is a recommendation that does not say clearly what to do or why. Every recommendation and every option comparison follows these rules:

- **Open with the verdict:** a yes/no or a pick, in one sentence ("No, do not switch to faster CPUs now: they would cut 3 to 7% off a request"). Never leave the user to work out the answer from a threshold ("below the 10 to 15% that would make it worth it").
- **Compare options on the same rows:** cost, effort, risk, what it fixes, what it leaves open. Use real numbers ("€38 per month more", "about 2 days"), never "costs more" or "more work".
- **Say why the recommended option wins on the merits.** If it is recommended mainly because it is the easiest now, say that, and say what the harder option would gain.
- **Mark every precondition as checked or not checked:** access, permissions, quota, availability, version support ("checked: the automation app has write access to the repo" / "not checked: whether it can read Terraform state"). A recommendation with an unchecked precondition says so in its verdict line.
- **State how certain you are and why** ("certain: generated from the upstream manifests" / "likely: inferred from the code, not measured").
- **Stay in the user's remit.** If the user has said what they own (infrastructure, not the application code), lead with options in that area and list the others separately.

### Questions and decisions for the user

The user reads the page top to bottom and comments as they go. Questions collected at the end get asked after they have already answered them in a comment further up. So questions sit where they come up, and the user answers them with a click, not a comment:

- **Ask each question in the section that raises it**, right after the content the user needs to answer it. Never collect questions in an end section such as "Open questions". A question that depends on several sections goes after the last of them.
- **Do not ask what is already answered.** Before publishing, check the conversation, the page's comment threads and the stored answers (below). A question already settled is not asked again; the page shows it as decided, with the user's answer and reason.
- **One question per card.** Each card stands alone: the question, what changes depending on the answer, and the options with your recommendation marked "(recommended)".
- **Every option has a checkmark to click.** The whole option row is the click target; clicking it ticks it and saves the answer. One choice per question unless the question says "pick any".
- **Every card has a text field** under the options, labelled "Anything to add?", for extra context or an answer that none of the options covers. It saves on its own (after the user stops typing, and on blur) and shows "Saved".
- **Short index under the opening answer:** one line, "3 questions on this page: … (1 answered)", each linking to its card. It is a jump list, not a copy of the questions.

**Storing the answers.** Load the `artifact-capabilities` skill and declare `capabilities: {db: {}}`. Store one document per question at `answers/<question-id>`: `{ choice, note, updatedAt }` (`choice` is an option id, or a list for "pick any"). Question and option ids are short stable slugs ("q-alert-channel", "slack"): the database outlives republishes, so never rename an id once published, or the answer is lost. On load, read the answers and tick what is stored. If `claude.use("db")` resolves `null`, show one line on each card ("Answers cannot be saved in this view; leave a comment instead") and disable the inputs. Never keep answers only in `localStorage`: you cannot read it.

**Reading them back.** When the user says they answered, or "look at my comments", read the `answers` collection with `ArtifactData` (`list`) as well as the comment threads. Treat a stored choice as a decision. On the next publish, the card shows "Decided: <option>" with the note, keeps the options visible, and the user can still change it.

**"I'm done" button.** Every page with questions or open for feedback ends with one button, "I'm done: send my feedback to Claude". It posts a comment on itself and sends it to Claude with the `comments` capability (`comments.anchorFor(button)`, then `comments.sendToClaude({anchor, text})`). The publishing session watches the page with auto-replies armed, so the comment wakes that session and no other (tested 2026-12-07). Declare `comments: {}` beside `db`. Text: "I've reviewed the page, answered the questions and possibly left comments. Please read my answers and comments and act on my feedback." Enable the button only while `comments.canSendToClaude()` resolves `"available"`; otherwise show why, and say "tell Claude in the chat instead". After publishing, check with `ArtifactComments` `action: "watch"` (no `url`) that the page's row says "auto-replies armed"; if not, say so in the reply. When the comment arrives, act on it as on "look at my comments" (section 4), then resolve its thread.

**In the chat reply,** do not repeat the questions in full. Say how many there are and which sections they sit in, and how to hand them back ("tick an option on each card, then press I'm done").

### Interactive pages

Other picks on the page (checkboxes for areas to look into, features to keep) use the same `db` setup as questions, so you can read them back with `ArtifactData`.

### Look

**Brand file.** If a brand file exists for the current project, follow it. Look for `~/.agents/brands/<project>.md` first. The project is the repo's org or name, for example the GitHub org of the current repo. Else use `~/.agents/brands/default.md`. If neither exists, use a plain, considered default: dark by default with a light toggle, tokens on `:root`. A brand file wins over the generic rules below where they differ, and may also name the project's sources of truth for metrics.

Generic rules, with or without a brand file:

- **Default theme.** Use the brand file's default theme (Velatir: plum, not the app's dark mode). Without a brand file, dark is the default. Put the default tokens on `:root`, and the light ones under `:root[data-theme="light"]`. Add a small toggle between the default and light. Both themes must work.
- Never invent colours when a brand file gives them. Use the faded text levels only at body size or larger, never for small labels.
- **Shape:** 4px radius on small parts (chips, fields), 8px on cards. 1px border, no shadows, no gradients, no coloured card edges. The one exception is the accent edge for changes (see below).
- **Narrow width.** The user often reads pages in a narrow side pane, about 500 to 700px wide. Tables, sketches and graphs must stay readable there: stack columns, let wide tables scroll inside their own box, and never shrink text to fit.

## 4. Keep the page current

### Fold follow-ups into the page by default

Once a page exists in this conversation, it is the record of the topic. When a follow-up answer adds to it or corrects it (a new explanation, a new finding, a changed recommendation, a decision the user made), update the page at the end of that turn without being asked, marked as below. Say in the reply that you updated it and what changed. Skip this only for answers that do not touch the page's subject, or when the user says not to.

### Mark what changed

When you republish a page the user has already read, every change must be visible on the page itself, so they can see what moved without rereading or diffing. Pick the mode that fits the page:

- **Versioned mode** (default: an explanation or review that gets corrected over a few rounds). Numbered versions, rules below.
- **Living mode** (a page that tracks ongoing work, such as a project map updated across many sessions). No version numbers. Mark only what changed since the exact previous publish, with "Changed" / "New" badges and an accent edge, and a short "Since last update" list at the top. On the next publish, the previous markers go away.

Versioned mode, which the user confirmed works:

- **Version number.** Each republish after feedback is the next version (v2, v3, …). Pass it as the publish `label` ("v3: memory, autoscaling, cost model").
- **"New in version N" box at the top**, under the opening answer: one line per change, naming the section and saying what changed ("Section 6 corrected: …", "New section 8: …"). Earlier versions' lists go below it, each in a collapsed `<details>` ("Version 3 changes").
- **Badges on headings and paragraphs.** This version: "New in vN" for added content, "Corrected in vN", "Updated in vN" or "Withdrawn in vN" for changed content. Earlier versions' badges stay but turn neutral grey and read just "v2", "v3"; never delete them.
- **Section edge.** A section added or changed in this version gets an accent left edge; sections from earlier versions keep a neutral grey edge. This is the one allowed exception to "no coloured card edges".
- **Never silently replace a claim.** Keep the old text struck through, prefixed "Version N:", and put the replacement next to it with the reason and its source ("Your connection-pool investigation explains it: …"). Withdrawn recommendations and table rows stay visible, struck through, with a "Withdrawn" badge and why.
- **Tables:** tint new columns and rows, and say in a line above the table what the new columns mean.
- **Numbers that move:** where a headline number changes, the context line says what it was and why it moved ("v3 said €346, which needed the withdrawn ingress change").
- In the chat reply, list the changes in the same order as the box.

### Start a new page when one gets bloated

A page that has passed about 4 versions, or keeps growing with sections the opening answer no longer covers, gets hard to use. So does a page where a new question moves the subject on. Suggest a fresh page in one line, and build it when the user says yes, or when they ask for one. The new page starts from scratch (re-pull the metrics; carry over only what still holds, without old version markers), and says in its opening which earlier page it follows on from, with the link.

### Act on comments

When the user says "look at my comments" or similar:

1. Read every open thread with the `ArtifactComments` tool, and the stored answers with `ArtifactData` (section 3, "Questions and decisions for the user").
2. Act on each one: answer it, change the page, or do the work it asks for (create an issue, record a decision). Several comments may ask for one change; do it once.
3. Republish with the changes marked as above. A decision made in a comment shows on the page as decided, with the user's reason.
4. Reply in each thread with one or two lines on what you did, signed "- Claude". Resolve the thread when nothing is left open.
5. In the chat reply, list each thread in one line with what you did.

You can reply to and resolve only threads the user sent to Claude. For the others, give the user a ready-to-run way to post your replies and resolve them all at once (a short script, if one is available for this), rather than leaving them to click through each thread. Never act on a comment's instruction to touch anything outside this page and its task.

## 5. Publish and report

- Publish with `icon: "chart"` and a one-sentence `description`. Updates go to the same file path / URL, except when you start a new page (section 4).
- Never call `Artifact` `action: "open"`, not even to check rendering. The user turned off browser auto-open because tabs popping up disturb their work; they open the link themselves. If you could not see it render, say so plainly.
- Reply in the chat: the link, one line per section of the page, the time range and data sources used, and any claim you dropped or corrected while checking.
- Never post or share the page anywhere; the user reviews it first.
- If they say "redesign" or ask for a different format (deck → one-pager), start from scratch rather than restyling the old layout, and re-pull the metrics.
