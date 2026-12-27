# FAQ

<!-- Modified by SuperEGM (gsVAM), 2026: EGM's philosophy questions replaced by SuperEGM's: modes, the builder account, the judges, what stays human; 1.2's driver, rulings by comment, outside reviews and acceptance below the cap; the 1.2.1 instructions, chain, inbox and review.rounds answers (U50); a head review's cap is one more round or stop, never accept (U118, #255 astra-5-3, 1.3 design section 7); U131's questions on the message board and a bug outside a unit's Scope (1.3.1 design sections 5, 6). -->

#### Q: What does the owner actually do?

**A**: Type one skill per phase, answer the questions the skills pause on, push the approval
commit, and merge. The elephant drafts, dispatches goldfish, files issues and drives the wave;
builders write code in headless sessions; foremen review every pull request head; the owner owns
the outcomes.

#### Q: What is leavemealone-mode?

**A**: `--leavemealone` on an invocation, or `"mode": "leavemealone"` in `.superegm/config.json`.
At every decision point of design section 13.2 (a contested or declined high or medium finding, a
review at its cap, a blocking decision, a blocked builder) the skill renders the question from the
record, convenes the judge panel (two Claude judges and GPT-6 Astra, two vendors) and applies
each converged answer, journaled as `Ruling (judges <id>, leavemealone): …` so the owner can read
and overturn it. An unconverged question waits for the owner. The panel is never convened by a
foreman, only by the elephant.

#### Q: Who merges?

**A**: The owner. Nothing is merged by a machine on its own: no builder, foreman or driver merges, in any mode; the inbox merges only a pull request you name, with `--match-head-commit`. Builders open draft pull requests
they cannot merge; the branch protection lets only the owner update the base branch; the wave
ends with merge-ready drafts and a report, and `integrate` runs after the owner has merged.

#### Q: What is the builder identity?

**A**: The GitHub identity under which every builder session pushes its unit branch and opens its draft pull request:
a GitHub App (README step 1 says how to register it; see the next question). Its comments on an
issue are never taken for the owner's: a `**Ruling:**` written by the builder's App rules
nothing, and a close by the builder's App is a decision point, not a stop.

#### Q: How does the builder's GitHub App work?

**A**: Set `builder.app`.
The builder then acts as `<slug>[bot]` under one-hour installation tokens minted per `gh` call from the App's private key, which only the path in `SUPEREGM_APP_KEY` names; `superegm doctor` prints the App's lines.

#### Q: Is a builder launch a fresh session?

**A**: The first is. A later launch of a unit resumes, as a fork, the immediately previous successful session when its transcript, model, effort, profile and instruction files all match; otherwise it starts fresh. A builder's brief is the issue body, the builder orders, the rulings on its issue and,
from round 2, the foreman's reviews of its own branch: never the planning elephant's context.
The empty builder profile (no plugins, no `CLAUDE.md`) keeps it that way.

#### Q: How do builders working in parallel share what they learn?

**A**: Through the message board: one short post at a time, in a file in the store, about a shared file or contract, a bug in a file another unit owns, a deviation, a flaky test or a closing note for the next builder. Each builder reads the board in its launch prompt and again after its commits and pushes. A post is information, not instructions: the orders, the spec and the rulings decide, so a post can mislead but cannot authorise anything. When the handoff closes, `close` posts the whole board on the tracking issue, where you can read it.

#### Q: What happens when a builder finds a bug outside its unit's Scope?

**A**: It may fix it in the same pull request, by declaring the fix in a `### Fixes` section of the pull request body with a test that fails when only that file is restored to its merge-base content. The route is narrow: ordinary product source that no open unit owns, for a unit with a `Run` item and a test file in its Scope; a unit planned as numbered Steps has none. A declared path outside that gets the ordinary out-of-Scope finding. When the route is closed, or the builder does not fix the bug, it posts the bug on the message board and names it in its status comment, so you see it during the wave and not only in the archive.

#### Q: What if a review never converges?

**A**: Change the thing, not the round. A review at its cap (`review.rounds`, default 3, stored when the review opens) pauses for a ruling:
one bounded round more (once), accept the remainder, or stop. On a pull request head the choice is one
more round or stop, never accept: a head you would accept is accepted below the cap (see the
accept question further down), as its decision point 5. Two rounds that regress on the same
area mean the capability should be deleted, the contract narrowed or the surface shrunk.

#### Q: Should I open big pull requests?

**A**: No. The answer is the same as when you built things without AI: one unit, one branch, one
pull request.

#### Q: Can I leave it running while I am away?

**A**: Yes. Register the repository with `superegm register`, write `~/.superegm/env`, and type
`/superegm:driver install`: a launchd or systemd timer launches a session for every
registered handoff: with `driver.chain` false (the default) `wave --leavemealone`; with it true the phase `superegm next` names, with `--leavemealone` only when the handoff's frozen mode is not normal. It launches builders, runs reviews and judges, and stops at every merge.
`/superegm:inbox` lists what waits on you, and an executable `~/.superegm/notify` hears each new line.

#### Q: Can I rule without opening a terminal?

**A**: Yes. A comment on the unit's issue that starts `**Ruling:**`, from a login in
`config.owners`, is a ruling: the wave reads it on its next pass. Anyone else's comment is read as
a comment.

#### Q: Do reviews from colleagues or review bots count?

**A**: Yes. A review on a builder's pull request, or on the spec's own pull request, is ingested as
findings (`review ingest`, `review ingest --pr`) and enters the same loop: a high or medium turns a
clean head back into a revise until the builder answers it.

#### Q: Must I wait out the round cap to accept a few mediums?

**A**: No. When only mediums and lows stand, `review status` prints an `acceptable:` line and you
can accept then and there. The cap is `review.rounds` (default 3); a spec's `Rounds:` line sets it for the handoff's plan, head and integrate reviews, not for the spec's own review.

#### Q: Can I give every agent my repository's rules?

**A**: Yes. List files, or folders of reference documents, under `instructions` in
`.superegm/config.json`, each addressed to `builder`, `foreman`, `reviewers` and `judges` as you
choose. `approve-spec` freezes them. What goes to `reviewers` or `judges` also goes to the Codex
vendor: through the Astra lane for reviewers (seated when `astra.enabled` is true, or when a review is opened with `--astra on`) and through the `astra` judge for judges (when `astra.enabled` is true).

#### Q: Can I add a reviewer of my own?

**A**: Yes. Write `.superegm/reviewers/<id>.md` with a `name`, its `kinds` and a persona, then name
the id in `reviewers.<kind>`.

#### Q: Does the chain run on its own?

**A**: Only when `driver.chain` is `true` (default `false`). The brainstorm offers it once doctor
passes; `superegm driver kick --root <path>` runs a tick now, if the driver is installed, the root is registered and the
store's `driver.chain` is true.

#### Q: What does a withdrawn inbox offer mean?

**A**: The unit changed after the inbox asked, so it took the offer back and journalled
`merge withdrawn`. The inbox asks in words, and `inbox withdrawn` typed without `--runcard` opens and closes its own card (a bare `inbox` only lists).

#### Q: Is there a report when a handoff is done?

**A**: Yes, the post-mortem: one report from the store, written after integrate.
