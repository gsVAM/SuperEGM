# SuperEGM

<!-- Modified by SuperEGM (gsVAM), 2026: U01's skeleton filled in by U11; U11's README restructured for the public with diagrams; the 1.2 docs sweep (U29); the 1.2.0 release README: what's new, install from GitHub and why, the setup map, the documentation table.; the inaugural public README (1.2): the pitch, the story, the feature tour, the compact review figure; the Licence paragraph names the restored brainstorming files (U83); the 1.2.1 workflow order, key tables and subsections (U50); the 1.3 release README: the owner's release/1.3 draft rebased onto 1.2.1's sections, tracks and lineage, the sweep, memory and context, the engineering practices, human and agent work kept apart, the view for engineering leaders, what it is not, "Fixed in 1.3" (U118, 1.3 design section 7); the first public README: a description of what it is and how to set it up, the release history, what's-new and fixed-in sections and every version note removed; a quick start; configuration; the workflow end to end, with its terms; a landing page: every section moved word for word into the reference pages under docs/, and the landing page links to them; U131's builder contract: the public description names behaviours, the builder's own tests, the base and head runs, the fix route, the message board and The Algorithm (1.3.1 design sections 3.1, 4 to 6, 8). -->

<p align="center"><img src="docs/assets/logo.png" width="420" alt="SuperEGM: a caped elephant and a masked goldfish"></p>

<h3 align="center">An AI engineering team that ships reviewed pull requests,<br>keeps track of its own work, and can never merge without you.</h3>

<p align="center"><strong>The Super Elephant-Goldfish Model</strong> · one Claude Code plugin, from an idea to merged pull requests</p>

<p align="center">
  <a href="https://github.com/gsVAM/superegm/releases/latest"><img src="https://img.shields.io/github/v/release/gsVAM/superegm?label=release" alt="Latest release"></a>
  <a href="https://github.com/gsVAM/superegm/actions/workflows/tests.yml"><img src="https://github.com/gsVAM/superegm/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-d97757" alt="A Claude Code plugin">
  <img src="https://img.shields.io/badge/licence-Apache--2.0%20%2B%20MIT-blue" alt="Licence: Apache-2.0 and MIT">
</p>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="docs/setup.md">Setup</a> · <a href="docs/why.md">Why</a> · <a href="docs/tour.md">Tour</a> · <a href="docs/workflow.md">Workflow</a> · <a href="docs/configuration.md">Config</a> · <a href="docs/leaders.md">For leaders</a> · <a href="#documentation">All docs</a></p>

SuperEGM turns Claude Code into a small, disciplined software team that works in your GitHub repository. You describe an idea. A team of agents brainstorms it with you. Reviewers who have never seen your conversation pick the design apart until it holds. The approved design becomes one GitHub issue per unit of work, and fresh builders work those issues in parallel, each on its own branch, each writing its own tests for the behaviours its plan names, each opening its own pull request under the team's own GitHub identity, never yours. Every pull request is reviewed again, against the design and against CI, before it reaches you.

Then you merge. Only you can.

## The problem with one AI session

Ask one AI session to design, build and check a feature, and four things go wrong:

- **It drifts.** Hours in, the design in its head is no longer the one you agreed on.
- **It grades its own homework.** The session that wrote the code is the worst judge of it.
- **It forgets.** A decision you made before lunch is gone by the evening.
- **It gets distracted.** It reads a comment about a bug that was fixed months ago and goes off to fix it again. In Google's own traces, sessions with an unprompted bug detour took 70% more steps and 77% more tokens.

SuperEGM splits the work in two. The **elephant** is your own long-memory session: it brainstorms, plans and remembers. The **goldfish** are fresh, isolated agents (reviewers, judges, a foreman, builders) that see only the artifact in front of them, so they catch what the elephant can no longer see. [Why it exists →](docs/why.md) · [Memory and context →](docs/memory-and-context.md)

## One session against a team

| | One long AI session | SuperEGM |
| --- | --- | --- |
| **Design** | Lives in the chat, changes as it goes | A written spec, reviewed by agents who never saw the chat, frozen at a sha256 on approval |
| **Plan** | Implicit | One plan per unit that names its behaviours, reviewed against the spec and filed as a GitHub issue; the builder writes the tests |
| **Who checks the code** | The session that wrote it | A fresh foreman per pull request head, which re-runs the checks itself, plus CI |
| **Who merges** | Whoever holds the credential | Only you: a repository ruleset keeps every agent identity off the base branch |
| **Git history** | Your name on everything | Agent commits under the SuperEGM GitHub App, your commits and merges under yours |
| **What is done** | Whatever the session remembers | Tracks with status and closing evidence |
| **Stale TODOs and rules** | Read as instructions | Found by the sweep, verified against the code and git history by a fresh agent |
| **After the build** | A long transcript | A journal, review records, rulings, launch records and a post-mortem |

## A week with SuperEGM

- **Monday, 9:00.** Describe a feature in a paragraph. Four agents brainstorm it with you and write the design.
- **9:40.** Reviewers who never saw your chat find the gaps. The spec is fixed until it holds, and you approve it.
- **10:15.** The plan files itself: one GitHub issue per unit, each naming the behaviours its builder must pin with tests.
- **10:30.** Builders start in parallel, each on its own branch. A foreman reviews every pull request and sends back what is not right.
- **Overnight.** Judges rule on disputes. One question splits them, so your phone asks: *"I'd rule (b): the builder's test covers it. Rule (b)?"* You say yes.
- **Tuesday, 8:00.** Six pull requests are clean and waiting. You read them and merge. Nothing merged itself.
- **Friday.** The work is closed with evidence, a post-mortem shows where the time went, and a sweep finds what this week made stale.

[The full walkthrough →](docs/tour.md)

## The workflow

```mermaid
flowchart LR
  B0["Brainstorm"] --> P1["Review spec"]
  P1 --> H1["You approve"]
  H1 --> P2["Plan"]
  P2 --> P3["Review plan"]
  P3 --> P4["File issues"]
  P4 --> P5["Wave: build and review"]
  P5 --> H2["You merge"]
  H2 --> P7["Integrate"]
  P7 --> PM["Post-mortem and sweep"]
  classDef human fill:#fde68a,stroke:#b45309,color:#1f2937
  class H1,H2 human
```

The yellow steps are yours. Everything else is done by agents, and each one is checked by another agent that never saw the work being made. [The workflow, step by step, with every term explained →](docs/workflow.md)

## What you get

- **Specs reviewed by strangers.** A panel of isolated reviewers, each with its own lens, goes round after round until nothing serious is left. The approved spec is frozen by its hash, and no builder starts until the base branch has exactly those bytes. [→](docs/tour.md#think-it-through-before-anything-is-built)
- **A plan you can read on GitHub.** Each unit of work becomes an issue with the behaviours it must add or change, the files it owns and its definition of done. Blocked-by links mean independent units build in parallel. [→](docs/tour.md#a-plan-you-can-read-on-github)
- **Builders you don't have to trust.** Each builder is a fresh session with an empty profile, writing the tests for its unit's behaviours itself, under its own GitHub identity with one-hour tokens. A foreman re-runs every check itself and runs each behaviour's test, which fails on the base and passes on the head; a deleted or weakened test outside the unit's planned test files is a high finding, and an unjustified change inside them a reviewer's finding. A builder that finds a bug outside its Scope may fix it only through a declared, tested fix in ordinary product source no open unit owns, and says so on the message board either way. [→](docs/tour.md#builders-you-do-not-have-to-trust)
- **A message board for the builders.** Builders of one handoff post what the others will hit, as information and never as instructions, and the board is archived on the tracking issue when the handoff closes.
- **Design review that deletes before it polishes.** The `zoom-out` reviewer works through The Algorithm: question every requirement, delete, simplify, accelerate, automate last.
- **Steer from your phone.** A live board on the tracking issue, and one inbox that lists only what needs you. Each question is in plain words with a recommended answer, so "yes" is enough. [→](docs/tour.md#see-everything-steer-from-anywhere)
- **Leave it running.** In leave-me-alone mode the judges rule for you, and the driver keeps waves moving overnight. You wake up to merge-ready pull requests. [→](docs/tour.md#leave-it-running)
- **A second model vendor, if you want one.** An optional GPT reviewer and judge sit beside the Claude ones, so a verdict is not one vendor agreeing with itself. [→](docs/setup.md#install)
- **Every piece of work tracked, with evidence.** Releases, units, fixes and redesigns form a tree. Each one is done only with the evidence the store records, so an agent can check before it starts. [→](docs/tracks-and-sweep.md)
- **Stale instructions caught first.** The sweep finds TODOs about fixed bugs, abandoned specs and rules-file lines about deleted code. A fresh agent checks each one against the code before it is called stale. [→](docs/tracks-and-sweep.md#staleness-the-sweep)
- **Practices enforced, not suggested.** Spec-driven design, behaviours pinned by tests, evidence over claims, CI gates, small units and a human merge each sit behind a gate that a script, GitHub or a fresh agent checks. [→](docs/practices.md)
- **Agent work and human work, kept apart.** Builders commit as the SuperEGM GitHub App, never as you, so `git log` shows which lines an agent wrote. [→](docs/identity.md)

## Built by SuperEGM

SuperEGM builds itself. When the README was written, 181 of the last 200 commits on `main` were by `superegm-builder[bot]`. The other 19 were the owner's own commits and merges. On one of its own plans, building shared files in parallel fit 25 units into 5 waves instead of 9. These are SuperEGM's own records, not a benchmark. [What it does and does not claim →](docs/why.md#built-by-superegm)

**What it is not:** a tool for one-line fixes, host-neutral (it needs Claude Code and GitHub), a cost claim, safe to run unattended on a shared workstation, or autonomous at the merge. [The full list →](docs/why.md#what-it-is-not)

## Quick start

**You need** Claude Code, `git`, the GitHub CLI (`gh`) logged in, `python3`, and a GitHub repository you own with CI on pull requests.

1. **Install** the plugin from this repository's marketplace:

   ```sh
   claude plugin marketplace add gsVAM/superegm
   claude plugin install superegm@superegm
   ```

2. **Set up the repository once** (about 15 minutes; [Before the first run](docs/setup.md#before-the-first-run) has every step): register a GitHub App for the builders, create an empty profile for them, protect your base branch so only you can update it, and make sure CI runs on `pull_request`. Then run `superegm doctor`: one line per prerequisite, `ok` or what to fix.
3. **Describe an idea** in Claude Code in that repository. The brainstorm turns it into a written design that ends in a list of units of work.
4. **Run the phases**, one command each: `/superegm:review-spec`, `/superegm:plan`, `/superegm:review-plan`, `/superegm:file`, `/superegm:wave`. Builders open draft pull requests; each one is reviewed before it reaches you.
5. **Merge** the pull requests that come back clean. Nothing merges without you.

[Your first project](docs/setup.md#your-first-project) walks the same path in more detail.

## Documentation

| Document | Read it when |
|----------|--------------|
| [Setup](docs/setup.md) | You are installing, or setting up a repository before the first run |
| [Configuration](docs/configuration.md) | You want to change who merges, the builders' tools, models, reviewers, the round cap or the mode |
| [Why SuperEGM](docs/why.md) | You want the problem it solves, its sources, its philosophy and what it is not |
| [Memory and context](docs/memory-and-context.md) | You want to know what each agent sees, and what it never sees |
| [A tour](docs/tour.md) | You want the week-long story and every feature in detail |
| [The workflow](docs/workflow.md) | You want every step and term, how a review works, how a wave works and the eight phases |
| [Engineering practices](docs/practices.md) | You want to know what enforces each practice, and the documentation the workflow keeps |
| [Human work and agent work](docs/identity.md) | You want the identity boundary and the audit trail it gives you |
| [Tracks and the sweep](docs/tracks-and-sweep.md) | You want lineage, closing evidence and stale-material checks |
| [For engineering leaders](docs/leaders.md) | You are weighing throughput, review cost, risk and what is not measured yet |
| [Skills](docs/skills.md) | You want every command, one line each |
| [Getting started](docs/getting_started.md) | You are installing, setting up a repository, or want the phases and modes in one place |
| [Claude Code](docs/claude.md) | You want the platform facts: adapters, hooks, isolation, what a builder can and cannot do |
| [FAQ](docs/faq.md) | You have a question about merging, the builder's GitHub App, leaving it running, or reviews that do not converge |
| [Privacy](docs/privacy.md) | You need to know what leaves your machine, and to whom |
| [Releases](docs/releases.md) | You are cutting or verifying a release |
| [Credits and licence](docs/credits.md) | You want the five projects SuperEGM is built on, and the licence of every file |
| [The designs](https://github.com/gsVAM/superegm/tree/main/docs/specs) | You want the full design of any part: every unit and every amendment, as reviewed and approved |
| [Index](docs/index.md) | You want everything else, including the shared runtime resources |

## Credits, privacy and licence

SuperEGM is built on Google's [Elephant-and-Goldfish Model](https://github.com/google/elephant-goldfish-model), Jesse Vincent's [superpowers](https://github.com/obra/superpowers), [claudex-loop](https://github.com/chaseai-yt/claudex-loop) and [graphify](https://github.com/Graphify-Labs/graphify) ([credits](docs/credits.md)). It has no hosted service and sends no telemetry ([privacy](docs/privacy.md)). Apache-2.0 and MIT ([licence](docs/credits.md#licence)).

---

Built by its own workflow: every unit of SuperEGM was specified, reviewed, built by a fresh builder, reviewed again and merged by its owner. The documentation index is [docs/index.md](docs/index.md).
