# Tracks and the sweep

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Lineage: every piece of work is a track", "Staleness: the sweep") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Lineage: every piece of work is a track

A release, a handoff, a unit, a respec, a fix found halfway through a build, a feature, a redesign: each is one **track**. A track has:

- a **kind**: `release`, `handoff`, `unit`, `respec`, `fix`, `feature`, `redesign` or `other`;
- a **status**: not started, in progress, done or dropped;
- its **origin**: the track it came from;
- **links**: the issues, pull requests, specs and records it touches;
- **closing evidence**: what shows it is done, or why it was dropped.

Tracks form a tree that can branch in any direction: a fix can come out of a unit, a feature out of a handoff, the work of a redesign out of the stopped unit it replaces. Handoffs, units and respecs are tracks already: they are derived from the store each time and never written, so an existing store has its tree from the first `superegm track list`. You add the rest, a release, a fix, a feature, with `superegm track add`.

```mermaid
flowchart TD
  R["A release<br/>in progress"] --> H1["Handoff A<br/>done: closed 2026-11-20; 7 units landed, 0 not"]
  R --> H2["Handoff B<br/>in progress"]
  H1 --> U1["Unit U1<br/>done: PR merged"]
  H1 --> U2["Unit U2<br/>done: PR merged"]
  U2 --> BF["Fix found in U2<br/>done: PR merged"]
  H1 --> RD["Redesign<br/>dropped: owner: replaced by handoff B"]
  H2 --> U3["Unit U3<br/>in progress"]
  H2 --> RS["Respec R1<br/>done: approved"]
  H2 --> U4["Unit U4<br/>not started"]
  H2 --> FE["Feature that came out of handoff B<br/>not started"]
```

*An illustrative tree, not a real build.*

**A track is done only with evidence the store records.** A landed unit shows `pr:#<n> merged <date>`, a stopped one who stopped it and why, a closed handoff `closed <YYYY-MM-DD>; <k> units landed, <m> not`, a superseded handoff the handoff that replaced it, an approved respec its commit; the owner's own word is stored as `owner: <text>`. The helper never states a fact the store does not hold.

**Why it matters.** The failure Google's Agent Distraction study measured is an agent spending effort on work that was already finished. A track that says **done**, with its closing evidence, is the thing an agent can check before it starts: this bug was fixed in that pull request, this redesign was dropped for that reason. Lineage also answers the question every reviewer and every new owner asks: *why does this exist, and what did it come from?*

| Without tracks | With tracks |
| --- | --- |
| A TODO names a bug; the agent cannot tell it was fixed last week | The bug's track is done, with the pull request that fixed it |
| A side fix found during a build is a comment nobody can find later | It is a track whose origin is the unit it was found in |
| "Is the redesign still on?" means reading three threads | The redesign's track is dropped, and says what superseded it |
| A feature that grew out of a handoff is a new list with no history | Its origin is the handoff it came from |

**Who reads tracks.** Your own Claude Code session: before it starts on a bug, a TODO, an issue or a plan item, it runs `superegm track find` on it, and if a track for it is `done` or `dropped` it says so and shows the evidence first; the brainstorm does the same for a new topic. The inbox keeps a stopped unit's `redesign` row until its track has a child, that is until you have linked the redesign's work with `track origin`. The sweep uses a track's status as evidence. Builders, the foreman, reviewers and judges do not read tracks.

**The `superegm track` command.** `superegm track list [--status …] [--kind …] [--open]` prints one line per track, derived and owned, and `track show <id>` its history, its origin chain and its children. `track find <text>` matches a whole token (an id or a link exactly, so `#301` finds `issue:#301` and `pr:#301` and never `#3010`; a title or evidence by whole words) and prints one line per match, status first. The forms that write take `--runcard` and, typed without it, open and close their own `track` card: `track add --kind <kind> --title <text> [--origin <id>] [--link <link>]…` adds an owned track, `not started`, and prints its id `T<n>`; `track set T<n> --status <status> [--evidence <text>]` changes an owned track's status (`done` and `dropped` need evidence); `track link T<n> <link>` adds a link; `track origin <id> <origin id>` sets the origin of any track, derived ones included, and refuses a cycle. A derived track's status cannot be set by hand: `track set` on one says it is derived from the store. Owned tracks live in the store's `tracks/tracks.json`, outside your working tree like the rest of it.

**Tracks and GitHub.** A unit's GitHub issue is still its builder's brief and the place you rule; the live board is still on the tracking issue. A track is the record of status and lineage across all of them, including work that never had an issue.

## Staleness: the sweep

Agents follow what they read. A TODO about a fixed bug, a spec nobody approved, a line in `CLAUDE.md` about a module that no longer exists: each one is an instruction to an agent, and a wrong one.

`/superegm:sweep` looks for that material across the repository. It reads three sources, TODOs, specs and rules files:

- **TODOs, FIXMEs and XXXs in tracked code** (not under `docs/specs/` or `tests/`). One that names an issue or a unit is a candidate with that issue's state and the matching track's status as evidence; one that names nothing is a candidate only when its line is more than 90 days old;
- **specs** under `docs/specs/` that were never approved and have not changed in 90 days (an abandoned draft), or whose latest approval was voided. Whether a spec's design still matches the code is `/superegm:drift-report`'s job, not the sweep's;
- **lines in rules files** (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md` at any depth, `.claude/**/*.md` and the files of `instructions`) that name a path the repository no longer has.

**Nothing is called stale on suspicion.** The helper gathers the candidates and the evidence a checker cannot gather itself (the line's blame date, the file's recent git log, the state of each issue it names, each matching track's status, whether each path exists), and judges nothing. Each batch of up to 20 candidates then goes to a separate, fresh `superegm:sweeper` that reads only its batch and the repository at `HEAD`, and answers each candidate `stale`, `still true` or `unsure` with the evidence it cites; `stale` needs evidence. The agent that found a candidate is not the agent that convicts it: the same split of finding and judging that runs the rest of SuperEGM.

```mermaid
flowchart LR
  S["Sweep finds<br/>candidates"] --> C["Fresh subagent checks<br/>the code at HEAD and its history"]
  C -->|confirmed| ST["Stale<br/>with its evidence"]
  C -->|still true| K["Kept"]
  ST --> Y["Reported to you<br/>you decide"]
  classDef human fill:#fde68a,stroke:#b45309,color:#1f2937
  class Y human
```

The sweep changes nothing: it shows you the `stale` rows grouped by file, each with its evidence and a suggested change (delete the TODO, update the line, mark the spec abandoned), then the `unsure` rows, and counts the `still true` ones. Making any change is a separate request of yours. This follows the lesson of Google's cleanup agents, which confirmed a TODO and its reason were obsolete before proposing a change; it is not a claim that SuperEGM will match their acceptance rate. Like everything else here, nothing reaches your base branch except by your merge.

### Three hygiene tools, three jobs

| Tool | What it checks | Against what | When |
| --- | --- | --- | --- |
| `/superegm:sweep` | TODOs in code, specs that were never approved or lost their approval, `CLAUDE.md` and other rules files | The code at `HEAD` and the git history, by a fresh subagent | Before a new spec, or whenever the repository has moved on |
| `/superegm:drift-report` | Every design document | The code | Typed by you after `/superegm:integrate` |
| `/superegm:clean` | Worktrees, refs and local files a wave left behind | The store | Automatic for finished units; typed for an abandoned wave |
