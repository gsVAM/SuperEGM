# Why SuperEGM

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Why it exists", "Built by SuperEGM", "What it is not") when the README became a landing page; links rewritten for this folder; U131's plan row and the builder's own tests (1.3.1 design section 3.1). -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Why it exists

Ask one AI session to design, build and check a feature, and four things go wrong:

- **It drifts.** Hours in, the design in its head is no longer the one you agreed on.
- **It grades its own homework.** The session that wrote the code is the worst judge of it.
- **It forgets.** A decision you made before lunch is gone by the evening.
- **It gets distracted.** It reads a comment about a bug that was fixed months ago and goes off to fix it again.

The first three are the problem Google's Elephant-and-Goldfish Model was built for. Google's Open Source Blog introduced it in October 2026 ([Introducing the Elephant-Goldfish Model plugin](https://opensource.googleblog.com/2026/10/introducing-elephant-goldfish-model-plugin.html)): an *elephant*, "a context-rich, long-horizon AI session that holds the end-to-end architectural vision and project memory", and *goldfish*, "stateless, zero-context sessions used strictly to validate specifications". Dave Rensin's essay [Elephants, Goldfish, and the New Golden Age of Software Engineering](https://drensin.medium.com/elephants-goldfish-and-the-new-golden-age-of-software-engineering-c33641a48874) makes the wider argument: design is the new code. SuperEGM is a fork of [google/elephant-goldfish-model](https://github.com/google/elephant-goldfish-model) that carries that idea from the design all the way to merged pull requests.

The fourth is what tracks and the sweep are for. In November 2026 Google's Developers Blog published [Agent Distraction](https://developers.googleblog.com/agent-distraction/), a study of millions of agent sessions in Google's own codebase. Among its findings, all from Google's internal traces:

- 13% of the file-reading sessions exposed the agent to an inline `TODO(bug/...)` or `FIXME(bug/...)` reference. Agents ignored the reference 94% of the time; in 6% of encounters they acted on that bug, and in 83% of those sessions the developer had not asked for it.
- More than two-fifths of those unprompted detours chased tickets that were already closed, fixed or obsolete. In over half, the bug was still open and the agent widened the job it had been given.
- Sessions with an unprompted bug detour took 70% more steps, 77% more tokens and 105% more wait time (statistically significant, p<0.0001).
- Google's response was cleanup agents that confirmed a TODO and its reason were obsolete before proposing to remove it. Over six months they removed thousands of obsolete references, with more than 95% of the changes accepted by human reviewers.

Their summary: "What is easy for humans to skim past in code, agents see as a call to action." SuperEGM's tracks and sweep take that lesson to a working repository: record what is finished so agents can see it, and check stale material against the real code and history before anyone deletes it. Google's figures describe Google's codebase and tooling; they are the reason for these features, not a forecast of what they will do in yours.

SuperEGM splits the work between two kinds of session, which answers the first three:

- The **elephant** is the long-memory session, yours. It brainstorms, drafts, plans, drives the waves and remembers everything. That memory is also why it is biased toward its own intentions.
- The **goldfish** is an isolated session: reviewer, judge, foreman, builder. Reviewers, judges and the foreman start with zero context; a builder is new on its unit's first launch and a fork of the previous one after (see below). It sees only the artifact and the evidence attached to its dispatch, so it finds what the elephant can no longer see.

The philosophy:

- Separate remembering from judging.
- Attach evidence, never context.
- Make "clean" a property of bytes at a commit.
- Keep the human on every merge.
- Converge across more than one model vendor, so a verdict is not one vendor agreeing with itself.

### One session against a team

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

## Built by SuperEGM

SuperEGM is built with SuperEGM, and its own records are the only numbers this README quotes about it. Every design in [docs/specs/](https://github.com/gsVAM/superegm/tree/main/docs/specs) went through the workflow described here: brainstormed, reviewed by isolated reviewers until it converged, cut into units filed as GitHub issues, built by fresh builders that write their own tests for the plan's behaviours under the SuperEGM GitHub App, reviewed head by head, and merged by its owner. The issues, pull requests and review comments are public in this repository.

> **What this README does not claim.** Tracks and the sweep have no field measurements yet, and nothing here quotes someone else's numbers as SuperEGM's result. Where a figure appears, it comes from SuperEGM's own build records or from the cited source, and says which.

## What it is not

- **Not for one-line fixes or quick spikes.** The per-unit process is deliberately thorough.
- **Not host-neutral.** It needs Claude Code and GitHub; there is no GitLab support, and the Astra lane needs the Codex CLI.
- **Not a cost claim.** Many reviewers at high effort cost tokens, and nothing here says it is cheaper than another way of working.
- **Not unattended-safe on a shared workstation.** Run the driver on a machine you would let a session act on alone.
- **Not a tamper-evident audit system.** GitHub holds the durable record; the store is local.
- **Not autonomous at the merge.** No mode, flag or timer merges without your word; the inbox merges only when you say so.
