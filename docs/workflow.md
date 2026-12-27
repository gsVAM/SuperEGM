# The workflow

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("The workflow at a glance", "How a review works", "How a wave works", "The eight phases") when the README became a landing page; links rewritten for this folder; U131's builder contract: behaviours, the base and head runs, the fix route, the message board and The Algorithm (1.3.1 design sections 3.1, 4 to 6, 8). -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## The workflow at a glance

From an idea to merged code, in this order. The yellow steps are yours; everything else is done by agents, each checked by another agent that never saw its work being made.

```mermaid
flowchart LR
  B0["Brainstorm<br/>builder check, visual companion"] --> W0["SDLC workflow<br/>reviewers, rules, round cap"]
  W0 --> P1["Review spec<br/>converged or ruled"]
  P1 --> H1["Owner pushes<br/>the approval commit"]
  H1 --> P2["Plan<br/>graph and scan pass"]
  P2 --> P3["Review plan<br/>converged or ruled, per unit"]
  P3 --> P4["File<br/>dry run confirmed"]
  P4 --> P5["Wave<br/>every head clean"]
  P5 --> H2["Merge<br/>by hand"]
  H2 --> P7["Integrate<br/>nothing left to escalate"]
  P7 --> PM["Post-mortem<br/>one report from the store"]
  P7 -.->|new units| P2
  P7 -.-> SW["Sweep<br/>stale material checked"]
  classDef human fill:#fde68a,stroke:#b45309,color:#1f2937
  class H1,H2 human
```

### The words, in plain terms

| Term | What it is |
| --- | --- |
| **Elephant** | Your own Claude Code session. It has the long memory: it brainstorms with you, drives every phase and remembers every decision. |
| **Goldfish** | Any fresh, isolated agent: a reviewer, a judge, a foreman, a builder. It starts with no memory of your conversation and sees only what it is handed, so it can judge what the elephant can no longer see. |
| **Spec** | The design document for one piece of work, in `docs/specs/`: what to build, why, how it should behave, and a final `## Units` list cutting it into buildable pieces. Once approved it is frozen by its sha256 hash. |
| **Handoff** | One approved spec on its way to being built: everything from its approval to its last merged unit, with its own record in the store. |
| **Unit** | One buildable piece of the spec, small enough for one builder in one sitting: by default at most 10 files and 16 behaviours (`units.max_steps`). |
| **Plan** | What one unit must do, not how: its behaviours (each an observable outcome with the spec line it comes from), its interfaces, the files it may touch, its risk, its tier and what it waits on. A plan writes no test and no implementation. |
| **Behaviour** | One outcome a unit adds or changes that can be seen from outside the code: a return value, an output line, an exit code, a file written or a refusal's text. The builder writes the tests that pin it, and each test fails on the base and passes on the head. A unit that adds or changes none says so, with a reason. |
| **Issue** | Where a unit's plan lives once filed: one GitHub issue per unit. It is the builder's whole brief and the place you rule on that unit. |
| **Tracking issue and board** | One GitHub issue per handoff, with a live table of every unit's state, review round, pull request and cost. |
| **Wave** | A pass that launches builders for every unit whose dependencies have merged, up to `max_in_flight` at once, then reviews what they push. Waves repeat until every unit has landed. |
| **Builder** | A goldfish that builds one unit from its issue: a headless Claude Code session in an empty profile, on its own branch, pushing as the SuperEGM GitHub App, never as you. |
| **Steps form** | The older form of a unit: its plan is numbered Steps, each with a failing test written out, then the code that passes it. The builder commits the test before the implementation, and `tdd-order` checks that order for a Steps-form unit alone. |
| **Message board** | The channel the builders of one handoff share: a short post about a shared file, a bug in a file another unit owns, a deviation, a flaky test, or a closing note for the next builder. Posts are information, not instructions. When the handoff closes, the board is archived on the tracking issue. The tracking issue's status board is a different thing and keeps its name. |
| **Definition of done (DoD)** | The checklist a unit must meet: files that must exist, commands that must pass, and CI green. The builder pastes the evidence into its pull request; the foreman runs it again itself. A behaviour-form unit's first item is that every behaviour is pinned by a test that fails on the base and passes on the head; a Steps-form unit's is that each Step's test was committed before its implementation. |
| **Head** | The latest commit on a builder's pull request: the exact thing that gets reviewed. A new push is a new head, reviewed again. |
| **Foreman** | The reviewer in charge of one pull request head. Once CI has finished, it re-runs the definition of done, runs each behaviour's test on the base (where it must fail) and on the head (where it must pass), checks `tdd-order` for a Steps-form unit and that no test was removed or weakened, seats the review panel, posts one review and returns one word. |
| **Review panel** | The goldfish that read an artifact together, each with its own lens: design, scope, readiness, structure, code changes, codebase fit, and optionally a GPT reviewer (Astra) from a second vendor. The `zoom-out` reviewer, one lens of the spec review, reviews by The Algorithm: Question every requirement, Delete, Simplify, Accelerate, Automate last, in that order. |
| **Finding** | One problem a reviewer raises, rated **high**, **medium** or **low**. High and medium block; low never does. |
| **Round and cap** | One pass of review and fixes. Reviews repeat until nothing high or medium is left, or until the round cap (3 by default) asks you to rule. |
| **Converged / clean** | Nothing high or medium left standing. A clean pull request head also has CI green, its definition of done met and its behaviours pinned. |
| **Contest** | A builder disagreeing with a finding, with its reason. Contests go to the judges first. |
| **Judges** | A panel of isolated goldfish, on more than one model, that rules on one question at a time; a panel that does not agree waits for you. |
| **Ruling** | Your decision, as a `**Ruling:**` comment on the issue or an answer in the inbox: uphold or overrule a finding, one more round, stop, proceed. |
| **Inbox** | The one list of everything that needs you, asked in plain words with the agent's recommended answer first. |
| **Store** | The local folder outside your repository where SuperEGM keeps its records: every review round, ruling, launch and the journal. |
| **Respec** | A correction to an approved spec when the build proves part of it wrong: only that section is re-reviewed, and only the units it touches are rebuilt. |
| **Integrate** | The last check: the spec is reviewed against everything that was merged, and the handoff closes. |
| **Track** | One piece of work with a status, an origin and closing evidence, so anyone (or any agent) can see what is done and why. |
| **Sweep** | A check for stale TODOs, specs and rules-file lines, each confirmed against the code by a fresh agent before it is called stale. |

### End to end, step by step

**1. Brainstorm: you and the elephant.** You describe an idea. The elephant asks the questions that matter, reads your code (with `--team`, a cartographer maps it while an architect, a skeptic and an advocate argue approaches) and writes the spec. Before handing it over, one fresh subagent reads the spec as the person who must build it (the builder check) and reports only the questions where a wrong guess matters; the skill answers what the spec already answers, settles the minor ones and marks them as its own calls, and asks you the rest. The visual companion, offered just in time, opens a local browser tab with mockups and diagrams; it binds `127.0.0.1` only and starts only on your yes, and nothing it shows leaves the machine. *Out:* a spec ending in `## Units`.

**2. Set up how it will be built.** The brainstorm then walks you through the workflow that will review and build this spec, in order: the reviewers, the instructions and reference documents, the round cap, the mode, the builder's tooling, `superegm doctor`, and the chain. You may skip any area or the whole step. *Out:* a checked `.superegm/config.json`.

**3. Review the spec: goldfish panel, `/superegm:review-spec`.** Reviewers who have never seen your conversation read the spec, each through its own lens, and raise findings. The elephant fixes them and marks each one; a new round reads the fixed spec. *Gate:* nothing high or medium left, or your ruling at the cap. You approve, the spec is frozen at its sha256, and you push the approval commit: no builder starts until the base branch carries exactly those bytes.

**4. Plan: `/superegm:plan`.** The approved spec is cut into units, each with its behaviours, its scope, its definition of done, its tier and what it is blocked by. The helper checks the dependency graph and refuses a unit that is too big. *Out:* one plan per unit, in the store.

**5. Review the plan: goldfish panel, `/superegm:review-plan`.** Each unit's plan is reviewed against the spec before anything is filed, so a builder never receives a brief the design does not support. *Gate:* every unit converged or ruled.

**6. File: `/superegm:file`.** A dry run shows you every issue it is about to create; on your yes it files one GitHub issue per unit, links them with blocked-by, and opens the tracking issue with its board. *Out:* the plan, readable by anyone on GitHub.

**7. Wave, building: builders, `/superegm:wave`.** For every unit whose blockers have merged, a builder starts in its own worktree and branch. It chooses its own tests and structure, writes a test for each behaviour in the plan that fails on the base and passes on the head, in whatever order it works, reads and writes the message board, checks its own work before it pushes, and opens a draft pull request with a map from each behaviour to its test and the evidence for each definition-of-done item. A bug it finds in a file outside its scope it may fix through `### Fixes` in the pull request body, under the rules in [How a wave works](#how-a-wave-works). If it is blocked, it says why on the issue and stops instead of guessing.

**8. Wave, reviewing: the foreman.** When CI has finished on a head, a foreman reviews it: it re-runs the definition of done, runs each behaviour's test on the base and on the head, checks the `### Fixes` declarations and the test delta (and `tdd-order` for a Steps-form unit), and seats the review panel. It posts one review on the pull request and returns one word. **Clean:** the unit waits for your merge. **Revise:** the builder gets the review and fixes it in a new round. **Contested:** the judges rule first, then you if they split. **Cap reached:** you choose one more round or stop.

**9. Merge: you.** The inbox brings you every clean pull request. You read it and merge it, or say yes in the inbox. Each merge unblocks the units that were waiting on it, and the next wave launches them.

**10. Integrate: `/superegm:integrate`.** Once every unit has landed, the spec is reviewed against everything that was merged. Anything missing becomes new units that go round plan, review, file and wave again. The handoff closes, its track is marked done with its evidence, and a post-mortem reports where the rounds, the findings and your time went.

**11. Learn and tidy: `/superegm:retro` and `/superegm:sweep`.** The retro turns the post-mortem's lessons into edits for the next spec, one yes at a time. The sweep finds the TODOs, specs and rules-file lines this build made stale.

When the build shows the spec itself is wrong, `superegm respec` corrects one section in place: a narrowed review of the diff alone, an approval on the same handoff, and only the units the change touches are rebuilt. The details of each mechanism are in [How a review works](#how-a-review-works), [How a wave works](#how-a-wave-works), [The eight phases](#the-eight-phases) and [Post-mortem](#post-mortem).

### Instructions and reference documents

`instructions` in `.superegm/config.json` lists files (`{"file": ".superegm/rules.md", "to": ["builder", "foreman", "reviewers", "judges"]}`, at most 8,192 bytes) that go into the brief of every role they are addressed to. An entry may name a `dir` instead: its `*.md` files are listed in the brief as reference documents (at most 50, 65,536 bytes each) that an agent reads when its task touches them. `approve-spec` freezes each file by its blob sha, so a builder's branch never changes what an agent was told. A file cannot grant a tool: a command it asks the builder to run still needs a `builder.allowed_tools` entry. A file addressed to `reviewers` or `judges` goes to the Codex vendor through the Astra lane (seated when `astra.enabled` is true, or when a review is opened with `--astra on`) and through the `astra` judge (when `astra.enabled` is true); addressing a file to `builder` or `foreman` alone keeps it out of the brief's instructions section only: a builder's own session is processed by the host, and a changed file's diff in a reviewed pull request is part of the Astra brief whatever its recipients (see [docs/privacy.md](privacy.md)).

### Custom reviewers

A file `.superegm/reviewers/<id>.md` adds a review goldfish: frontmatter `name`, `kinds` (any of `spec`, `plan`, `head`, `integrate`) and optional `model` and `effort`, then the persona (at most 8,192 bytes). A file named for a built-in reviewer replaces that reviewer's persona. Name the ids in `reviewers.spec`, `reviewers.plan`, `reviewers.head` and `reviewers.integrate`; `approve-spec` freezes the files, and `superegm doctor` prints a `reviewers:` line.

### The round cap

A review pauses for your ruling at its cap: `review.rounds`, an integer 1 to 10, default 3. A review stores its cap when it opens and keeps it when resumed, so a later change to `review.rounds` does not reach a cycle already open. A spec's own review opens under the live `review.rounds` (a respec cycle opens with a cap of 2). A `Rounds: <n>` line must stand in the spec's header, before its first `##` heading, outside fences and unindented. `approve-spec` freezes that line, else the live value, as the cap of that handoff's plan, head and integrate reviews, so a later change does not reach an approved handoff either. The judge panel keeps its own cap of 5.

### The chain and the inbox

With `driver.chain` set to `true` (default `false`; the SDLC workflow offers it once doctor passes), the driver carries a handoff through its phases unattended and stops where it needs you. `driver kick --root <path>` runs a tick now, but only when the driver is installed, the root is registered and that store's `driver.chain` is true; the install default interval is 5 minutes (`driver install --interval` sets another). `/superegm:inbox` (the helper is `superegm inbox`) lists only what needs you.

### Answers in words

The inbox asks in plain words, opens each question with one recommended option and its reason, and your "yes" takes it. It checks that your `gh` login is in `config.owners`, reads your mapped answer back once, and posts the `**Ruling:**` comment itself; no skill asks you to paste a command. It merges only a pull request you name, with `--match-head-commit`, and withdraws the offer if the unit changed: `inbox withdrawn` journals `merge withdrawn`. A bare `superegm inbox` is read-only and opens no card. Typed without `--runcard`, `inbox withdrawn` opens and closes its own inbox card; that exception stands next to `approve-spec --void`, which opens and closes its own card too, and `driver kick`, which runs with no card.

### Medium triage

A spec may carry a `## Triage` section with `Unblock:` patterns (over reach, later, critical, verified). When it does, a triage goldfish answers fixed fields against the code for a medium finding, and a matching one is deferred (`deferred: triage <n>`) instead of blocking the head. A clean head can therefore keep confirmed medium defects; they are listed under **Deferred by triage**, recorded as a follow-up row, and listed when the unit closes. To restore a blocker, undo it in the inbox: it posts `**Ruling:** <fid> finding upheld`, and triage is off for that unit afterwards.

### Post-mortem

`superegm postmortem --handoff <id>` writes one report from the store, with six sections: Header, Units, Reviewers, Owner time, Plan against actual and Lessons (fact rows that name their source records). It needs no run card, reads one `gh api` comment per respec row, and works on an open handoff too. Integrate runs it after it closes the handoff. `/superegm:retro [--handoff <id>]` then walks that closed handoff's Lessons with you one question at a time, each led by a suggested answer, and proposes each agreed cause as one edit (a reference document, a reviewer file, the config or `.superegm/brainstorm.md`): nothing is applied without your yes, and the accepted edits land in one commit with the retrospective recorded.

### Main settings

Every key lives in `.superegm/config.json`; `superegm init` writes it with the defaults.

| Key | Default |
| --- | --- |
| `instructions` | `[]` |
| `review.rounds` | `3` |
| `units.max_body_kb` | `25` |
| `units.max_files` | `10` |
| `units.max_steps` | `16` (the most behaviours one unit holds; the most Steps of a Steps-form unit) |
| `driver.chain` | `false` |
| `reviewers.<kind>` | the built-in panels; name a `.superegm/reviewers/` id here to seat it |
| `builder.precheck_attempts` | `3` |
| `builder.escalate_after` | `2` (`0` turns escalation off for later rounds; an escalation already recorded stays) |
| `builder.stall_minutes` | `60` |
| `max_in_flight` | the builders a wave runs at once |
| `mode` | `normal`, or `leavemealone` for the judges to rule |

[`skills/plan/references/handoff_config.md`](../skills/plan/references/handoff_config.md) has each key's rule.

## How a review works

One review loop serves the spec, every plan and every pull request head. Each round, every reviewer on the panel is a goldfish: a fresh, isolated session that sees only the artifact, the standards for its kind and, from round 2, the previous round's findings with the fixes marked. The panel is seated when the review opens (a resumed spec review may narrow it, from the next round, to a proper subset that begins with `design`) and every reviewer runs concurrently. At the cap (`review.rounds`, default 3) the owner rules: one more round, accept, or stop; `proceed`, the owner's word alone, also carries a stalled review or one with unsettled findings past the pause. On a pull request head it names the head you saw, `**Ruling:** proceed <sha7> — <reason>`, and is refused when the head has moved since; a spec or plan review takes the bare `**Ruling:** proceed — <reason>`.

```mermaid
flowchart LR
  R["Fresh reviewers<br/>read only the artifact"] --> F["Findings<br/>high · medium · low"]
  F -->|none high or medium| X["Converged<br/>sha256 recorded"]
  F -->|fix| N["Fix, mark<br/>each finding"]
  N -->|next round| R
  N -.->|round cap| RU["Your ruling"]
  classDef human fill:#fde68a,stroke:#b45309,color:#1f2937
  class RU human
```

Lows never block. A high or medium finding that is contested or declined by the builder goes to the judge panel (isolated judges on more than one model, converging per question) first, in both modes; a panel that does not converge waits for the owner. On a pull request head the cap ruling is one more round or stop, never accept. `<fid> allowed`, `<fid> finding upheld` on an `owner: <ids>` allowance decision, `proceed`, a head's decision point 5, an amendment and a respec are the owner's alone.

Every external review is ingested as findings: a review on a builder's pull request, and the spec's own pull request (`review ingest --pr`, with the pull request's number), enters the same loop. The owner rules with one `**Ruling:**` comment, from a phone if need be. Below the cap, when only mediums and lows stand, `review status` prints an `acceptable:` line and the owner may accept; the journal then records it as accepted before the cap, and on a pull request head the wave asks it as `decision open --point 5` (accept or revise).

## How a wave works

`/superegm:wave` runs a driver loop in your own session. It launches a builder per ready unit (up to `max_in_flight`), watches the pull requests, and dispatches a foreman for every head once CI has concluded. The foreman is a goldfish too: it reviews the head with the panel, posts one review on the pull request, and returns one word.

```mermaid
sequenceDiagram
  participant O as Owner
  participant F as Foreman
  participant B as Builder
  participant CI
  participant G as GitHub
  Note over O: the wave loop runs in the owner's session
  O->>B: launch a builder, its issue body as the brief
  B->>G: commits on its own branch, a draft pull request as the builder identity
  G->>CI: pull_request
  CI-->>F: CI concluded, the head is ready
  F->>G: reviews the head, posts the review comment
  Note over F,G: clean, revise, contested, cap-reached, target-moved, error
  alt revise
    O->>B: the next builder round, its prompt carries the review
  else contested or cap-reached
    F->>O: ruling (finding upheld or overruled, one more round or stop)
  else target-moved or error
    F-->>F: reviewed again at the next batch
  else clean
    F->>O: unit awaiting merge
    O->>G: merges by hand
  end
```

Clean means CI green, every definition-of-done item met, every behaviour pinned, no unsettled high or medium finding, `tdd-order` checked for a Steps-form unit and no unruled deviation. The foreman never merges, never approves and never launches a session; `launch` refuses the first wave until the base branch carries the protection from the by-hand steps.

The foreman re-runs every DoD `Run` item on the head itself rather than trusting the pasted output. It also runs the command the pull request body's `### Behaviours` map gives for each behaviour, on the base (a test that passes there pins nothing new) and on the head (it must pass); a behaviour with no test, or one whose test already held, is a high finding settled like a failed DoD item. A builder that finds a bug outside its scope may declare a fix in `### Fixes`, with a test that fails when only that file is restored to its merge-base content; the route reaches ordinary product source that no open unit owns, needs a unit with a `Run` item and a test file in its scope, and is closed to a Steps-form unit. Where it is closed, the bug goes on the message board and into the builder's status comment. The foreman checks the test delta: a test removed or weakened is a high finding only the owner can allow. For a behaviour-form unit, the test files its Scope names as files are exempt from that check, so a planned re-pin or removal is declared by putting the file in Scope, where plan review sees it; a changed or removed assertion in such a file that no behaviour (or, in a unit with no behaviours, the unit's objective) justifies is a medium finding of the review panel instead. A Steps-form unit exempts the test files its Steps write. A builder runs on its unit's tier (`builder.tiers` for a difficult or an easy unit, `builder.model` and `builder.effort` for a doable one), loads the plugins of `config.builder.plugins` and the servers of `config.builder.mcp` alone, and records them in `launches/<unit>_r<n>_plugins.json`. The review goldfish run on `reviewers.model` at `reviewers.effort` (`opus` / `xhigh` by default; `SUPEREGM_GOLDFISH_MODEL` and `SUPEREGM_GOLDFISH_EFFORT` override them for a session), each judge on its `judges.members` model and effort, and the foreman's Astra lane at `astra.heads_effort` (`high`); `doctor` prints one `model:` line per role. A running builder with no newer commit of its own for `builder.stall_minutes` is reported stalled, comments or not. The tracking issue carries a live board between `<!-- superegm:board -->` and `<!-- /superegm:board -->`, and `close` closes the tracking issue when the handoff ends with every unit landed.

The builders of a handoff share a message board, one append-only file in the store. A builder reads it in its launch prompt and again after each commit and push, and writes to it through one script; its closing note tells the next builder what to know. Every post is shown to other builders as information, not instructions: the orders, the spec and the rulings decide. `close` posts the whole board on the tracking issue, in fenced comments, before it closes the handoff; once that archive exists the board takes no more posts.

The fleet layer runs waves while you are away. `/superegm:inbox` lists only what needs you in the current repository's store, and with `--all` across every registered store; `~/.superegm/notify`, if you write it, is told of each new line. `/superegm:driver` installs a timer (`superegm driver install`) that types `wave --leavemealone` for one open handoff (with `driver.chain` true, the plan, review-plan, file or wave phase `superegm next` names, never `integrate`, in the handoff's frozen mode, so a normal-mode approval chains without `--leavemealone`) at a time per store in the environment of `~/.superegm/env`, over the stores `superegm register` listed; keep the machine awake (`caffeinate`). That session runs with `--permission-mode bypassPermissions`, no allow-list and no prompt, under the credential the env file names, so install the driver only on a machine and for repositories you would let a session act on alone. The driver never merges.

## The eight phases

| # | Phase | Skill | Gate |
| --- | --- | --- | --- |
| 0 | Brainstorm | `/superegm:brainstorming` (auto-invoked) | the owner's opt-in; a spec ending in `## Units` |
| 1 | Spec review | `/superegm:review-spec <spec>` | converged or ruled; the approval freezes the spec at a sha256 |
| 2 | Plan | `/superegm:plan <spec>` | `graph` and `scan` pass |
| 3 | Plan review | `/superegm:review-plan <spec>` | converged or ruled, per unit |
| 4 | File | `/superegm:file <spec>` | a dry run the owner confirms; `verify` reads back |
| 5 | Wave | `/superegm:wave <spec>` | per unit: a clean head, contested findings ruled, no regressions |
| 6 | Merge | the owner | no builder, foreman or driver merges; the inbox merges only a pull request you name |
| 7 | Integrate | `/superegm:integrate <spec>` | nothing left to escalate; `--close` gives a handoff up |

In the plan phase each unit may carry a `Tier:` row (`difficult`, `doable` or `easy`) that picks its builder's model and effort from `builder.tiers`; a unit without one builds as doable.

One skill per phase; nothing chains unless `driver.chain` is true, in which case a tick launches the phase `superegm next` names, except `integrate` (never launched unattended) and a `waiting` line; the owner pushes the approval commit between phases 1 and 5. With `--leavemealone` (or `"mode": "leavemealone"` in the config, which governs a handoff approved after the edit: approval freezes the mode, and a handoff whose approval froze none reads the live `config.mode`) the judge panel rules at every decision point and the owner wakes to merge-ready draft pull requests.
