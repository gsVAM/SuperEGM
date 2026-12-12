# A tour of SuperEGM

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("What it feels like", "What's inside") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## What it feels like

1. **Monday, 9:00.** You open Claude Code in your repository and describe a feature in a paragraph. With `--team`, four agents work the idea with you: a cartographer reads your code, then an architect, a skeptic and an advocate each argue an approach and challenge one another. Out comes a design document that ends in a list of units of work, and the brainstorm goes on to set up how this project will be built: which reviewers, which rules files, the round cap, the mode, the builder.
2. **9:40.** You type `/superegm:review-spec`. Reviewers who see only the document, never your chat, find the gaps: a missing error path, two sections that disagree, a unit too big to build alone. The spec is fixed and reviewed again until nothing serious is left. You approve it, and its hash is frozen.
3. **10:15.** With the chain on, plan, plan review and filing follow by themselves: one GitHub issue per unit, each a test-first plan a stranger could follow, linked to the units it depends on. In normal mode the chain stops once for you to confirm the filing.
4. **10:30.** Builders start, each a fresh session on its own branch, pushing as your SuperEGM GitHub App, never as you. Each checks its own work before it pushes. A foreman reviews every pull request, re-runs its checks and sends back anything that is not right.
5. **Overnight.** In leave-me-alone mode a panel of judges rules on contested findings instead of you. One question splits the panel, so it waits. Your inbox asks it in plain words, with the agent's pick first: "I'd rule (b): the builder's test covers it. Rule (b)?" You answer "yes" from your phone.
6. **Tuesday, 8:00.** You open the live board on the tracking issue. Six pull requests are clean and waiting. You read them and you merge. Nothing merged itself.
7. **Friday.** The handoff closes. Its track is done, with `closed <YYYY-MM-DD>; <k> units landed, <m> not` as its evidence, and each landed unit's track is done with its merged pull request. A post-mortem tells you where the rounds, the findings and your time went. Before the next spec, `/superegm:sweep` checks the repository for TODOs, specs and rules files that this week made stale.

## What's inside

### Think it through before anything is built

- **Team brainstorm.** `/superegm:brainstorming --team` (or `brainstorm.team` in the config) runs the brainstorm with four agents. A cartographer maps what your code already has. An architect, a skeptic and an advocate each work one approach in their own context and challenge each other's claims. They run as Claude Code agent teams when those are enabled, and as ordinary subagents otherwise.
- **A spec reviewed by strangers.** A panel of isolated reviewers, each with its own lens (design, readiness, structure, style, comprehension, scope and more), reads the spec round after round. Findings are rated high, medium or low and go back for fixes until nothing high or medium is left. The approval freezes the spec at a sha256, and no builder starts until the base branch carries exactly those bytes.

### A plan you can read on GitHub

- **One issue per unit.** The plan is cut into units, and each unit's issue is its builder's whole brief: the test-first plan, the files it owns and its definition of done. The plan is reviewed against the spec before anything is filed. Dependencies become blocked-by links between issues.
- **Built for parallel waves.** Units that edit the same file may build at the same time, and the shared-file order is only the order their pull requests merge in; a unit that needs another's code (calls its function, extends its change, consumes its interface) names it in `Blocked by`, because a code dependency needs an explicit blocker. A wave runs several builders at once (`max_in_flight`).
- **The right model for each unit.** Mark a unit `Tier: difficult`, `doable` or `easy`. By default, difficult units get Opus at high effort, easy ones get Sonnet, and doable units get the builder's default model. Every role (builder, reviewer, judge) has its own model and effort, and `superegm doctor` prints them.

### Builders you do not have to trust

- **Isolated builders.** A builder is a Claude Code session with an empty profile. The first launch of a unit is new; a later launch forks the immediately previous successful session when its transcript, model, effort, profile and instruction files all match, so a fix round may keep earlier context. It sees its issue, its orders and the rulings on its issue, never your planning conversation. It writes the failing test first, commits on its own branch, and opens a draft pull request under its own GitHub identity, a GitHub App with one-hour tokens, that cannot touch your base branch. It loads the plugins and MCP servers you list for builders, plus any organisation-managed plugins and hooks, and each launch records them.
- **A foreman that checks the work.** Every pull request head gets a foreman, another goldfish. It waits for CI, re-runs the definition-of-done commands itself rather than trusting pasted output, and checks the test delta, so a deleted or weakened test is a high finding. It then reviews the head with the panel, posts one review on the pull request and returns one word: `clean`, `revise`, or `contested` when a finding needs a ruling.
- **A second vendor, when you want one.** With the optional Astra lane (the Codex CLI), a GPT reviewer sits beside the Claude reviewers on every panel and a GPT judge on the judges' panel. Without it, panels are Claude-only and the record says so.
- **Judges for the hard calls.** In leave-me-alone mode, isolated judges on more than one model rule on contested findings, one question at a time, and a panel that does not converge waits for you.
- **A push that goes to one place.** `launch-builder` writes a `superegm-push` script into the launch's own folder next to the `gh` shim (mode 0700). It ignores its arguments and pushes `HEAD` to the builder's own branch, with no `-u`, and it is the builder's one push entry: there is no `git push` entry in its allow-list, which a prefix entry could not have kept off another ref. This removes the typed route to another ref and does not make one impossible: branch protection on the base branch stays the guard.
- **Notes from you reach every later launch.** A comment on a unit's issue that opens with `**Note:**` and then your text, from a login in `config.owners`, is carried into every later launch prompt of that unit under `# Owner notes`, oldest first.
- **Only what its author wrote.** A comment that was edited after it was posted never reaches a builder's prompt: an edited comment is left out of the prompt unless its record consumed it (a ruling's recorded text still stands), and the journal says `<form> ignored: edited`. A new ruling that cites a comment edited before it was recorded is refused. Deviation comments come from the builder or an owner alone, and a pull request review is carried into the builder's prompt only from an owner (a builder can still read any author's comments through `gh pr view <n> --comments`; they reach its context, not its prompt).

### See everything, steer from anywhere

- **A live board.** The tracking issue on GitHub carries a table that updates itself on every status pass: each unit's state, review round, pull request, what it waits on, the next action, what its builders cost, and its tier. An illustrative board, trimmed to eight of its ten columns:

  | unit | state | round | PR | waits on | next action | cost | tier |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | U1 #12 | landed | r2 posted clean | #20 | none | none | 6.84 | doable |
  | U2 #13 | clean | r1 posted clean | #21 | none | await-merge | 3.10 | easy |
  | U3 #14 | active | none | #22 | ci | foreman dispatch | 2.45 | difficult |
  | U4 #15 | pending | r5 posted cap-reached | #23 | q4 | decision 2 | 11.37 | doable |

- **One inbox.** `/superegm:inbox` lists only what needs you: in this repository, or with `--all` across every repository you registered. If you write an executable `~/.superegm/notify`, it receives each new item, so a phone notification is one script away.
- **Answer in words.** The inbox asks each question in plain words, led by the agent's recommended answer and a one-line reason, so a "yes" is enough; it posts the ruling under your login and goes on.
- **Rule from your phone.** A `**Ruling:**` comment on a unit's issue, from an owner, is a ruling. You never have to open a terminal to unblock a unit.
- **Outside reviews count.** A review from a colleague or a review bot on a builder's pull request, or on the spec's own pull request, is ingested as findings and enters the same loop.
- **Accept early.** When only mediums and lows remain, the review says so, and you can accept without waiting out the round cap.

### Leave it running

- **Leave-me-alone mode.** Add `--leavemealone` and the judges rule at every decision point. You wake up to merge-ready draft pull requests.
- **The driver.** `/superegm:driver` installs a launchd or systemd timer that keeps your registered projects moving, one wave pass at a time, while you are away. It runs without permission prompts, so read the caution under [How a wave works](workflow.md#how-a-wave-works) first.
- **The chain.** With `driver.chain` on, a builder's exit or your answer starts the next step at once, and plan, plan review, file and wave follow your approval without a typed command.
- **The watchdog.** A builder with no new commit for 60 minutes (`builder.stall_minutes`, default 60) is reported as stalled, so it is not left quietly burning time.

### Shaped to your project

- **Your rules, pinned.** The `instructions` list sends a repository's rules files to the roles that need them (builder, foreman, reviewers, judges), frozen at approval by blob sha and recorded on every dispatch. A folder of reference documents is listed as an index each agent reads from when its work touches it.
- **Your own reviewers.** One file per reviewer in `.superegm/reviewers/<id>.md` adds a review goldfish, rewords a built-in one, and chooses which kinds (`spec`, `plan`, `head`, `integrate`) it reviews. `superegm doctor` prints which loaded.
- **Your own round cap.** `review.rounds` (3 by default) caps every review, and a spec's `Rounds:` line sets its own.
- **Triage you declare up front.** A spec's `## Triage` section lists, under `Unblock:`, the kinds of medium finding that may stop blocking a pull request head; a triage goldfish answers fixed questions about each one. Highs are never eligible.
- **A go-ahead when you want one.** On a pull request head, `**Ruling:** proceed <sha7> — <reason>` ends the review at any round and pins the head you saw (it is refused when the head has moved since); on a spec or plan review the bare `**Ruling:** proceed — <reason>` does the same, and the workflow goes on.
- **Builders set up once, and probed.** `superegm builder-setup` makes the builder's profile, MCP servers and allow rules from what you already use, and `superegm doctor --probe` runs one builder-shaped session to show they work before a real launch finds out.

### Faster builds, fewer wasted rounds

- **Shared files build in parallel.** Units that touch the same file can build at the same time; the shared-file order becomes the merge order, and a unit is relaunched only when its pull request really conflicts with the base. On one of SuperEGM's own plans, waiting for every shared file put 25 units in 9 waves; building them in parallel fit them in 5.
- **Builders check their own work.** Before it pushes, a builder runs the foreman's worktree checks, the definition-of-done commands and one self-review, and fixes what they find in the same session.
- **Fix rounds resume.** A later round resumes the builder's earlier session instead of reading the unit from scratch, with a fresh session whenever the resume cannot be trusted.
- **A stronger model when it is stuck.** A unit whose head reviews keep failing gets the stronger model on its next round.
- **Contests go to the judges first.** When a builder contests a foreman finding, the judge panel rules it in both modes, and you rule only what the panel does not converge on.
- **Outside reviews reach the builder whole.** A colleague's or a review bot's comment arrives as its full text, not its first line.

### A human on every merge

Builders push under their own GitHub identity, never yours, and open draft pull requests. A repository ruleset lets only you update the base branch. The foreman never merges or approves, and neither does the driver. SuperEGM brings you work that is reviewed, tested and clean, and the merge stays yours. See [Human work and agent work, kept apart](identity.md#human-work-and-agent-work-kept-apart).
