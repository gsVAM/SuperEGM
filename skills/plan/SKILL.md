---
name: plan
license: Apache-2.0
effects: external
effect_kinds: [state-store, start-session, github-write]
disable-model-invocation: true
description: >-
  Turns an approved spec into build units: one issue body per unit in the
  plan file, graphed into waves, scanned against the body rules and hashed
  in the store, blocking decisions answered in place. Use after
  /superegm:review-spec approved the spec and before /superegm:review-plan.
  Claude Code only.
---

<!-- Modified by SuperEGM (gsVAM), 2026: phase 2 of the SuperEGM loop (the plan file, graph, scan, decide); EGM's approval, review gate, dry run and filing steps live in review-spec, review-plan and file; `[--handoff <id>]`, `filed_elsewhere` and the handoff's directory (U20); the `Tier:` field (U33); the split rules, the `width:` line and the header's wave plan (U29); what a Step holds (1.2.1 §6.5); the scope-cite warning stated (U79); the `units.*` limits stated (U42); the driven wait and the typed run on a wait record, the frozen mode (U45); shared files are a merge order, `Blocked by` carries code dependencies (U65); the answered chain record taken as the owner's (U70); a `replan: R<n>` section rewritten with a `Corrected: R<n>` row (U90); a unit's own test file as a `Run` item and the full suite as CI's (U119, 1.3 design section 3.3); the 1.3.1 unit's Behaviours in place of Steps and a Review focus, what a good behaviour is, and `units.max_steps` read against behaviours (U122, 1.3.1 design sections 3.1 and 3.3). -->

<!-- Added by the elephant-goldfish-model Astra fork (gsVAM), 2026: the handoff skill. Not part of google/elephant-goldfish-model. -->

# Plan: approved spec to unit issue bodies

In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.

This skill runs in Claude Code only. In any other host reply with one line,
`plan runs in Claude Code only`, and stop.

## What it does

An approved spec (`/superegm:review-spec` wrote `approvals/<spec-slug>.json`
in the store) becomes a plan file: one `### U<nn>` section per row of the
spec's `## Units` table, each section the whole brief a builder gets (spec
section 9.1 and 1.3.1 design section 3.1: objective, interfaces, definition of done, behaviours,
decisions). The helper's `graph` parses the file under the approval, derives
the waves, renders one issue body per unit in the layout of
`references/issue_template.md` and hashes the unfiled bodies into the store
(`handoff_plan.md`, `handoff_units.json`, `unit_<id>.md`,
`handoff_bodies.md`, `state.json`); `scan` enforces the body rules one named
rule per line; `decide` answers a blocking decision in place. This skill
posts nothing to GitHub except a decision comment on an already filed unit:
`/superegm:review-plan` reviews the bodies and `/superegm:file` creates the
issues.

## Inputs

*   **`SpecPath`**: the approved spec, absolute or relative to the
    repository root.
*   **`[--handoff <id>]`** (optional, after `<SpecPath>`): the handoff to plan; by default the spec's latest
    approval's. An older handoff is frozen: the helper refuses it (`<handoff>: not the latest approval: plan the rows in the latest handoff`).

Ask for a missing `SpecPath` in plain chat.

## The helper

`<HELPER>` = `${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/superegm.py`
(Python 3.11 or later, standard library only). Run every command as one Bash
call, `python3 '<HELPER>' <subcommand> ...`, absolute paths in single quotes,
no chaining, pipes, redirects or environment variables; the Bash `timeout`
is the default. **One command at a time**: the helper is single-writer, so
let each command finish before starting the next. This skill's commands and
the files they write are in `references/handoff_plan.md` sections 4 to 6;
the body layout is `references/issue_template.md`; the repository config
`.superegm/config.json` is `references/handoff_config.md`. Every store
write runs under the run card of Step 1; `superegm scan` writes a derived
report only and needs no card. When the invocation named a handoff, pass `--handoff '<id>'` to `runcard open` and to every helper call below; without it the card carries the handoff it resolved.

## Step 1: Run card

1.  When `.superegm/config.json` is missing, run `python3 '<HELPER>' init
    --artifacts-dir '<a directory outside the working tree>'` and show the
    owner the by-hand steps it prints.
2.  Run `python3 '<HELPER>' runcard open --skill plan --artifact
    '<SpecPath>'`, adding `--mode leavemealone` only when the invocation said
    `--leavemealone`; otherwise the mode is `runcard open`'s default, the
    approval's frozen mode (`config.mode` for an entry with no `mode`). The printed id is `<CARD>`; every writing command below
    carries `--runcard '<CARD>'`. A card still open on this spec is marked
    interrupted by the new one.

## Step 2: The plan file

The plan file lives outside the store and the repository (for example next
to the store, `plan.md`); `state.json` records its path after the first
`graph`, so later runs need no `--plan`. Its layout and the unit schema are
`references/handoff_plan.md` sections 1 to 3: the title, the `Design:` line
naming the spec, `## 1. Issue template` (naming
`references/issue_template.md` or the repository's `issue_template`),
`## Global constraints` (one line each, exact values copied from the spec)
and `## 2. Units`.

Run `python3 '<HELPER>' orient --spec '<SpecPath>' --runcard '<CARD>'` before drafting
and again after every `graph` of Step 3 that exits 0; stop on its exit 1 with its line.
It writes `orient/map.md` (the repository map, with graphify's communities when that CLI
is installed) and, once a handoff is open, every unfiled unit's `orient/<unit>.md`, all under the handoff's directory,
copied from the repository's own files and never summarized. Read `orient/map.md` before
drafting.

1.  Read the spec's `## Units` table. For every row not yet in the plan
    file add one `### U<nn>: <title>` section by section 2's schema, its
    Behaviours by section 3's rules. A row the section's `Landed:` line names (a unit that landed in an earlier handoff) gets no section.
    Nor does a row filed in another handoff of the spec: `graph` lists them in `handoff_units.json`'s `filed_elsewhere` and refuses a section for one.
    Keep every section already there; a filed unit's section (one with an
    issue number in `state.json`) is frozen and stays byte-identical.
    Set `Tier:` on every section not yet filed (a filed one stays as it is, doable without the row) by section 2's criteria (`difficult`, `doable` or `easy`; a design left to the builder does not make a unit `difficult`): it picks the builder's model and effort, and a wrong tier costs rounds.
    A unit marked `replan: R<n>` (an unfiled unit a respec touched; `gate` refuses it
    `gate: <U> needs a re-plan after respec R<n>` and `next` prints `plan`) gets its section rewritten from
    the corrected spec, its Design range in the new approval's lines, with a `Corrected: R<n>` field row
    (`| Corrected | R<n> |`, comma-separated when several respecs touched it); `graph` alone records the row
    and clears the mark (a `decide` render does not), and the rewritten body goes back through
    `/superegm:review-plan`. The mark is written nowhere: the helper derives it on every read. The marked
    units are those listed in `touched` of an applied respec's `respec/R<n>.json` (in the handoff's
    directory, under the store's `file` kind) that have no `respec_comment_<U>_R<n>.md` in the handoff's
    directory itself, one level above `respec/` (they were unfiled at R<n>'s approval) and whose `handoff_units.json` `corrected` does not name R<n>.
    Read those files to find the sections to rewrite. An untouched unfiled unit is not rewritten: `graph`
    carries its Design range to the new approval's lines.
2.  Nothing is committed under the repository's docs: the plan file stays
    outside the tree, and the store keeps its copy.

**Splitting units** (spec section 9.1, amendment 9; the helper never splits a unit itself).
A unit's Scope stays within one subsystem, one module family: a helper module with the skill folder, references and tests that drive it (the docs are the sweep's).
A unit whose Scope would cross two is written as two units, with a `Blocked by` edge where one calls its function, extends its change or consumes its interface and the Shared files order for any file both edit, or split so that no file is shared.
The one exception is the release's closing sweep, `Blocked by` the rows it sweeps so that it closes the release.
A unit calling a function, extending a change or consuming an interface of another unit lists it in `Blocked by`; a `Shared files` order says only which pull request merges first, a merge order, so units sharing a file build in parallel for a handoff whose approval carries `rounds` (an approval without `rounds` keeps 1.2's serial edges).
`README.md` and `docs/claude.md` are edited by one closing unit per release (a docs sweep, or the release's last unit) and never by the others, which, where they would have edited them, append a `docs: see U<n>` note to their Objective's one sentence instead.
Shared test helpers are split per module: a unit adds its own test file, never a line in `test_helper.py` unless it owns it.
Size `L` is a split candidate: the `proportion` reviewer reports a unit over 10 behaviours, over `units.max_body_kb` (25 KB by default) or `units.max_files` (10 Scope paths), or whose Scope crosses subsystems.
`scan` refuses an unfiled unit over `units.max_body_kb`, `units.max_files` or `units.max_steps` (16, the most `B<n>` lines a unit may have), naming the unit, the limit and the value; a filed unit is never checked again.
A split that needs a row the spec's `## Units` table lacks goes through `approve-spec --amend-units`, typed by the owner outside this skill; never work around the frozen spec.

**Writing a behaviour** (1.3.1 design section 3.1; the full rules are section 3 of
`references/handoff_plan.md`). A unit's `Behaviours` section holds one or more lines
`- B<n>: <input or situation> — <expected outcome> (§<spec section>)`, numbered from B1 with no gap,
or the single line `- none: <reason>` for a unit that adds or changes no behaviour (a pure refactor, a move,
a change to prose only: prose is judged by reviewers, not pinned by new tests).
A good behaviour has one observable outcome (a return value, an output line, an exit code, a file written
or a refusal's text), inputs concrete enough that two builders would write tests that agree, and the spec line it comes from.
A behaviour the unit must preserve is not a behaviour: the existing tests and the test delta guard it.
A plan writes no test and no implementation: the builder writes both, and an example in a behaviour line is a suggestion that says so.
A unit with behaviours names, as Scope files, the test files its builder writes its tests in, `(create)` or `(modify)`,
and the `conftest.py` or fixture files those tests may touch (for example `tests/conftest.py`);
otherwise its Scope names an existing test file only when the unit changes what that file pins (a re-pin or a removal),
and the tests that guard behaviour it keeps stay out of Scope, so the test delta still guards them.
A code cite (`path:line`) is evidence, never a requirement: `scan` refuses one on an Interfaces or Produces line, and warns, without refusing, when a body has more than ten cites into its own Scope paths.
A unit with any `B<n>` behaviour carries at least one `Run` item that runs the unit's own tests.
A unit's DoD `Run` items never run the full suite (about 11 minutes, over a Bash call's limit): a unit's own test file is a `Run` item, and the full suite is covered by `CI green on the head`.

## Step 3: graph

Run `python3 '<HELPER>' graph --plan '<plan file>' --runcard '<CARD>'`. It
refuses, naming the file and line where one applies, on: a spec whose
sha256 no approval matches (back to `/superegm:review-spec`); an older
handoff (`graph: <handoff>: not the latest approval: plan the rows in the latest handoff`);
a section for a unit filed in another handoff (`graph: <U> is filed in <handoff>: no section for it`);
a plan-shape deviation (a missing block, an interfaces line, a
definition-of-done item, a decide item with one option or a default outside
its options, no `## Global constraints`); an unknown reference; a
`Blocked by` cycle; a shared-file chain that contradicts the blockers; a
filed unit whose section differs from the stored one. Fix the plan file and
run it again until it exits 0. It prints the handoff id, one `wave <n>: …`
line per wave, the `width:` line, the critical path and what it wrote.

Read the `width:` line before `scan`: `width: none`, or `width: chains <path>: U<a> > U<b> > … > U<n> (after U<b>); …`, every shared-file chain longer than two units with its forcing edge.
Split or re-scope until every wave holds two or more units where the spec allows it, then run `graph` again; under an approval with `rounds` a shared-file chain forces no wave, so split for a code dependency or a Scope crossing subsystems, not for a chain.
State the wave plan in the plan file's header, and why any wave is a singleton, as one `Waves:` line after the `Design:` line (for example `Waves: {U01, U02} → {U03}; U03 a singleton: it consumes both.`).
The `set` reviewer reads that line to grade a chain it names `low`; it checks it not.

## Step 4: scan and decisions

1.  Run `python3 '<HELPER>' scan --plan '<plan file>'`. It prints the per-unit numbers table
    (`bytes`, `fenced_share`, `steps`, `spec_range_bytes`, `ratio`; also
    written as `plan/scan/<unit>.json` in the handoff's directory for the proportion reviewer
    with its `warnings[]`, which never block), then one
    `<rule>: <unit>: <line>` per problem, then `scan: clean` or
    `scan: <n> problem(s)`. The rules are spec section 9.1's: `body-size`
    (over 49,152 bytes: split the unit), `checkbox`, `placeholder`,
    `consumes-undefined`, `consumes-producer`, `global-constraints`,
    `behaviour`, `form` (a body that reads as another form than its unit's, as when a template puts `{{behaviours}}` under another heading), `interface-cite`, `decision-blocking`, `units-limit` (an unfiled unit over
    a `units.*` limit, as above: split it through `approve-spec --amend-units`), and the raw-text
    `banned-term`, `mention`, `merge-marker`, `dod-missing`. A `units: units.<key>: …` line
    has no unit: that `units` value in `.superegm/config.json` is out of range, so fix it
    there. Fix the plan file, run `graph`, then `scan` again, until `scan: clean`.
2.  Every `decision-blocking` line is decision point 3: ask the owner one
    question whose options are the item's own `(a) …; (b) …` lines, the
    default marked, as the sole tool call in the turn; then run
    `python3 '<HELPER>' decide --unit U07 --decision D1 --answer '(b)'
    --runcard '<CARD>'` (or `--default`). In leavemealone mode the judges
    answer instead (`superegm judges question`, wired by the routing),
    which then runs `decide --unit U07 --decision D1 --default --judges
    <id>` or `--answer` with their choice.
3.  For an unfiled unit `decide` writes `; answer: (b)` into the item's
    line in the plan file and re-renders that unit's body, so the next
    `scan` is clean for it. For a filed unit it leaves the plan line, the
    body and `unit_<id>.md` as filed, records the answer in
    `state.decisions` and writes `decision_comment_<unit>_D<n>.md`
    in the handoff's directory: run `python3 '<HELPER>' scan --plan '<plan file>' --comment '<that file>'`,
    then post it with `GH_HOST=github.com gh issue comment <number> -R
    OWNER/NAME --body-file '<that file>'` under this card (its skill lists
    `github-write`), one Bash approval.

## Step 5: Report and close

1.  Tell the owner, in a few lines, the handoff id, the wave table from
    `handoff_units.json` (wave, unit, title, blocked by), the critical path
    and the scan numbers; no body text in chat.
2.  Run `python3 '<HELPER>' runcard close '<CARD>'`, except on a run that found a wait record, which
    runs `next clear` in its place (see Under the driver).
3.  Next: `/superegm:review-plan '<SpecPath>'` reviews every unfiled body;
    `/superegm:file` creates the issues once that review converged.

## Under the driver, and on a wait record

Under `SUPEREGM_ROLE=driver` (a tick of `/superegm:driver` started this session) nobody can be
asked. Where this skill would ask the owner in normal mode (Step 4 item 2's `decision-blocking`
question), or must stop in either mode (a split that needs `approve-spec --amend-units`), run
`superegm next wait --handoff '<id>' --phase plan --question '<text>' --runcard '<CARD>'` through
the helper (the question on one line, naming the item and its options). It writes the wait record
`chain/<handoff>.json` and closes the card; then exit. The owner answers in the inbox, which writes
the answer into the record, and the next tick runs this skill again.

A run, typed or driven, that finds a wait record for this handoff (`chain/<handoff>.json` in the
store) opens its card with `python3 '<HELPER>' runcard open --mode normal --skill plan --artifact '<SpecPath>'`
whatever the frozen mode (Step 1), and runs the phase on. A typed run that names no `--handoff` has
no `<id>` before its card exists: it opens the card as Step 1 says, reads `<id>` from the card's
record, and when `chain/<id>.json` exists opens its card again with `--mode normal` (the new card
marks the first interrupted) and passes `--handoff '<id>'` to every command below. A typed run asks
the owner the record's question directly (no new panel) and records the answer as a normal-mode run
does (`decide` by the owner, Step 4). A driven run is started only on a record with an `answer`: it
takes the record's `answer` where a typed run asks, with no new panel and no second `next wait` for
the same question. While that card is open the tick skips the handoff. At its end the run runs
`superegm next clear --handoff '<id>' --runcard '<CARD>'` through the helper in place of
`runcard close` (it closes the card itself): it removes the record only on confirmed progress and
otherwise keeps it, asked again as `stopped at plan by <by>: answer to go on`.

A driven run on an answered record (`answer`, `by` and `at` in `chain/<handoff>.json`) has opened its card with
`runcard open --mode normal` (above) and records the answer as the owner's, never as its own pick:
`decide --unit <U> --decision D<n> --answer '(<id>)' --runcard '<CARD>'` for the item the question named.
`decide` takes no note and `next clear` closes the card itself (`runcard close --note` would close it first), so
the record's `by` and `at` stay where `next answer` wrote them, in `waits/<phase>-<since>.answer.json`. The
owner's words are mapped to one of the question's options. An answer that cannot be mapped to one of them is
not guessed at: run `superegm next wait --handoff '<id>' --phase plan --question '<text>' --runcard '<CARD>'`
with a new question naming what it cannot be mapped to, no `answer`, and end (`next wait` closes the card; the
receipt of the unmapped answer stays in `waits/`). Otherwise the run ends with `superegm next clear`, as above. What the owner
does by hand still counts: a typed run of this skill takes the owner's answer as it did before the inbox.

## Leavemealone-mode

In leavemealone-mode (`--leavemealone` on the invocation, or the approval's frozen `mode`, else
`config.mode` for an entry with no `mode`) a
`decision-blocking` line of Step 4 (decision point 3, a `blocking: yes` item)
goes to the judge panel instead of the owner, and what the converged answer
applies is the one routing table
`${CLAUDE_PLUGIN_ROOT}/skills/judges/references/leavemealone.md` (this skill
carries none of its own). Render the item's question from the record:
`python3 '<HELPER>' judges question --unit <U> --decision D<n> --runcard <card>`
(its options are the item's own `(a) …; (b) …` lines). Then the panel sequence
of the reference: `python3 '<HELPER>' judges open --question <path> --evidence <paths> --parent <card>`
(the spec is the evidence; the panel's child card hangs under this card), the
dispatch of the `judges` skill (Astra through the runner, the Claude judges
through `superegm:judge`, `judges record`, `judges diff`, round by round), and
`python3 '<HELPER>' judges verdict --panel <id> --runcard <card>`. A converged
`(<id>)` is applied with
`python3 '<HELPER>' decide --unit <U> --decision D<n> --answer "(<id>)" --judges <panel> --runcard <card>`,
which rewrites the plan line of an unfiled unit (`; answer: (<id>)`) and
re-renders its body, so `graph` and `scan` again; a filed unit gets the comment
file of Step 4 item 3. An unconverged question stays open: under the driver run
`superegm next wait --handoff '<id>' --phase plan --question '<text>' --runcard '<CARD>'` naming it
and `judges/<id>/verdict.json` (a wait record, never a new panel on the next tick); typed, end the
invocation naming them and close the card; no wait record exists, so the inbox has nothing to answer, and the owner
answers in a typed `/superegm:plan` session.
