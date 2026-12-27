<!-- Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0.
Added by the elephant-goldfish-model Astra fork (gsVAM), 2026. -->
<!-- Modified by SuperEGM (gsVAM), 2026: the section 9.1 unit schema (interfaces, review focus, Steps, decisions with options), the plan file outside the store, the files and commands of the plan skill only; one directory per handoff (U32); the optional Tier field (U33); the `Waves:` line, the Size row's split candidate and the `width:` line (U29); what a unit pins and what a Step holds (1.2.1 §6.5); Q9 as the bar for a Step (U79); the `units.*` limits in the Size row (U42); the Shared files row, the blocker definition and the graph paragraph as a merge order (U65); the optional Corrected row (U90); the 1.3.1 unit's Behaviours section, line form and DoD item 1, what a good behaviour is, and the Size and Tier rows read against behaviours (U122, 1.3.1 design sections 3.1 and 3.3). -->

# The plan file: schema, the unit's Behaviours, files and commands

The plan file is the elephant's text, kept outside the store and the
repository and named by `--plan` on the first `graph` (`state.json.plan`
after). The helper `scripts/superegm.py graph` parses it strictly (any
deviation stops with the file and line number), copies it into the store as
`handoff_plan.md`, writes `handoff_units.json`, one `unit_<id>.md` per unfiled
unit and `handoff_bodies.md`, and never writes the plan file itself.

## 1. File layout

```markdown
# Handoff plan: <spec title>

Design: `/absolute/path/to/docs/specs/2026-11-03-webhooks-design.md`

Waves: {U01, U02} → {U03}; U03 a singleton: it consumes both.

## 1. Issue template

(the layout of references/issue_template.md, or the repository's
`issue_template`)

## Global constraints
- Python 3.11, standard library only
- <one line per project-wide rule of the spec, exact values>

## 2. Units

### U01: <title>
...one section per unit, as in section 2 below...
```

The `Design:` line names the approved spec (absolute, or relative to the
plan's folder). The `Waves:` line, the author's alone and checked by no
helper, states the wave plan and why any wave is a singleton; the `set`
reviewer reads it to grade a chain it names `low`. `graph` reads `approvals/<spec-slug>.json` in the store: the
spec's sha256 must equal the approval's, the handoff id is the approval's
(`<slug>-<6 hex>`, kept across a re-approval), and the store holds one
`<handoff id>/` directory per handoff, several side by side (a flat
1.0/1.1 store keeps its own layout, section 4). The `## Global constraints` lines
are rendered verbatim into every body.

## 2. One unit

```markdown
### U03: Webhook delivery worker
| Field | Value |
| --- | --- |
| Objective | One sentence: what exists when this unit is done. |
| Scope paths | `src/webhooks/queue.ts` (modify), `src/webhooks/deliver.ts` (create), `src/webhooks/deliver.test.ts` (create) |
| Design range | `docs/specs/2026-11-03-webhooks-design.md:140-171 (### 4.2 Delivery and retries)` |
| Blocked by | U01, U02 |
| Shared files | `src/webhooks/queue.ts`: after U01, before U05 |
| Risk | medium: touches the request path |
| Size | M |
| Tier | doable |

Interfaces
- Consumes: enqueue(event) -> Job (U01)
- Produces: deliver(job: Job) -> Result

Definition of done
1. Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)
2. Run `npm test -- src/webhooks/deliver.test.ts` — the unit's own tests pass
3. Exists `src/webhooks/deliver.ts`
4. CI green on the head

Behaviours
- B1: a job whose endpoint times out — retried, never duplicated (§4.2)
- B2: a job whose endpoint answers 410 — dropped, no retry (§4.2)

Decide before build
- D1 Retry ceiling? options: (a) 5 attempts; (b) 10 attempts; owner: the owner; default: (a); blocking: no
```

| Field | Rule |
| --- | --- |
| Heading | `### U<nn>: <title>`. Ids are stable: never renumber; a new unit takes the next number. |
| Objective | One sentence, not empty. |
| Scope paths | Comma-separated `` `path` (create\|modify\|delete) ``; a path may be a directory (a unit with a `B<n>` line still names a test file as a file, section 3); nothing else in the cell. |
| Design range | `` `path:start-end (heading)` `` into the frozen spec, start <= end. |
| Blocked by | `none` or unit ids, comma-separated. A blocker is a unit whose code this unit calls, whose change it extends or whose interface it consumes; a file both edit is a `Shared files` order, never a blocker. |
| Shared files | `none` or `` `path`: after U01, before U05 `` items separated by `; `. Read as a merge order: `after` merges after that unit, `before` merges before it; readiness reads `Blocked by` alone (an approval without `rounds` keeps 1.2's edges). |
| Risk | `low\|medium\|high: reason`. |
| Size | `S` (up to 3 scope paths), `M` (up to 8), `L` (more, which the per-unit check reports as a split candidate: over 10 behaviours, over `units.max_body_kb` or `units.max_files`, or a Scope crossing subsystems; `scan` refuses an unfiled unit over `units.max_body_kb`, `units.max_files` or `units.max_steps`, which caps a unit's `B<n>` lines). |
| Tier | Optional; `difficult`, `doable` or `easy`, set by the author: `difficult` when the unit holds a novel algorithm or an unverified platform behaviour, or it consumes the interfaces of more than one subsystem; `easy` when every behaviour is mechanical (a renamed output, a new refusal line, a constant); else `doable`. A design the plan leaves to the builder does not make a unit `difficult`: every unit leaves design to its builder. A difficult unit keeps a small Scope and few behaviours. The tier picks the builder's model and effort (`builder.tiers`; doable is `builder.model` and `builder.effort`); a section without it is doable; another word is refused as a bad `Size` is. |
| Issue | Optional; `#<n>`, an open issue in `config.repo` that `file` adopts instead of creating one; `graph` refuses a `#<n>` the spec's `## Units` section does not name; the dry run heads such a unit `### edit #<n> <unit> (old body sha256 <hex>)` where a created unit reads `### issue <unit>`. |
| Corrected | Optional; `R<n>[, R<m>…]`, the respecs a `replan: R<n>` section was rewritten from, its Design range then in the new approval's lines; `graph` alone records it as `handoff_units.json`'s `units.<U>.corrected`, which clears the mark, and moves `units.<U>.rendered_under` to the latest approval (a `decide` render records nothing); `graph` refuses another form, and an id that names no applied respec of the handoff (no approval entry of kind `respec` carries it). Each `graph` replaces `corrected` with the ids the row names now, so removing the row (or an id from it) brings the `replan: R<n>` mark back. Whenever the row names an id `corrected` did not hold, `graph` moves `rendered_under` to the latest approval and reads the section's Design range as written in its lines, uncarried, without checking that the section was rewritten or that R<n> touched the unit: write the row only on a section rewritten against the latest approved text. An unfiled section without it keeps the lines it was written under (`rendered_under`; a record written before U90 has none and counts as written under the last approval whose sha256 is its `design.sha256`, an after-void one included): `graph` renders its Design range carried from that approval through each later approval entry of the handoff (a respec's or an after-void one alike), by the `difflib` line map of each consecutive pair of approved texts, never rewriting the plan file; an approved text no commit holds is refused (`respec: no commit holds approval <sha7> of <spec>`). |
| Interfaces | One item per line: `- Consumes: <name> (U<nn>)` names what this unit uses and the producing unit; `- Produces: <name>` what later units rely on. A name is `fn(params) -> type` for a Python interface, `superegm <sub> <flags> → <stdout shape>; exit <codes>` for a helper subcommand, or `<file> key <path>` for a store field; `scan` matches on the identifier before `(`, the subcommand words, or the key path, and refuses a Consumes no sibling produces or whose producer is not a direct or transitive blocker. |
| Definition of done | Numbered items. Item 1 is always `Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)`; every other item is ``Run `<command>` — <what passing means>``, ``Exists `<path>` `` or `CI green on the head`. Only `Run` items are commands. Behaviour and fix commands may start with the segment heads of any of the unit's DoD `Run` items. |
| Behaviours | One or more lines `` - B<n>: <input or situation> — <expected outcome> (§<spec section>) ``, numbered from B1 with no gap; or a single line `- none: <reason>`. A unit has no review-focus section, no `Steps` section and no test code (section 3). |
| Decide before build | `- none`, or `- D<n> <question> options: (a) <option>; (b) <option>[; …]; owner: <owner>; default: (a); blocking: yes\|no` with two or more options and the default among them. `decide` appends `; answer: (b)` to the line of an unfiled unit; a `blocking: yes` item without an answer keeps the unit from passing `scan`. |

The graph: readiness edges are the `Blocked by` entries alone; the shared-file
`after` and `before` entries are a merge order (an approval without `rounds`
keeps 1.2's edges), so units sharing a file build in parallel. A unit's wave
is `1 + max(wave of its predecessors)`, predecessors being the `Blocked by` entries alone (an approval without `rounds` adds the shared-file orders). A
`Blocked by` cycle stops with the cycle listed. A shared-file chain that
contradicts the blockers stops with "shared-file chain contradicts the
blockers": fix the chain or the blockers; the helper never drops an edge
silently. The critical path is the longest chain by waves, ties broken by id.
There are no parts: a unit is one issue and one PR.

## 3. Writing a unit's Behaviours

A unit pins, and the builder may not change on its own: the spec range,
Scope, Blocked by, the Produces and Consumes lines and the DoD command; every
name and signature another unit consumes, with the return shape where a
consumer depends on it; the acceptance values (the spec's exact inputs and
outputs, and the refusal and error wording it fixes); the security, money,
atomicity, lock order and compatibility rules the spec states; the owner's
decisions. What only the code can settle is the builder's. A plan writes no
test and no implementation: the builder writes both, and the foreman checks
that each behaviour's test fails on the base and passes on the head.

A unit with behaviours names, as files, the test files its builder writes its
tests in, `(create)` or `(modify)`, and the `conftest.py` or fixture files
those tests may touch (for example `tests/conftest.py`), since the builder
chooses the fixtures and the Scope check still applies. Otherwise its Scope
names an existing test file only when the unit changes what that file pins (a
re-pin or a removal); the tests that guard behaviour the unit keeps stay out of
Scope, so the test delta still guards them. A unit with any `B<n>` behaviour
carries at least one `Run` item that runs the unit's own tests; the full suite
is covered by `CI green on the head`, never a `Run` item.

A unit's `Behaviours` section holds one or more lines

```markdown
- B<n>: <input or situation> — <expected outcome> (§<spec section>)
```

numbered from B1 with no gap, or a single line

```markdown
- none: <reason>
```

The `(§…)` citation names the section of the spec the behaviour comes from.
A good behaviour has one observable outcome, inputs concrete enough that two
builders would write tests that agree, and the spec line it comes from. A
behaviour is something the unit adds or changes, observable from outside the
code under test: a return value, an output line, an exit code, a file written,
or a refusal's text. A behaviour the unit must preserve is not a behaviour: the
existing tests and the test delta guard it, and a DoD `Run` item runs them. A
unit that adds or changes no behaviour writes the `none` line, and DoD item 1
then holds trivially; such units include a pure refactor, a move, and a unit
that changes only prose (docs, personas, prompts). Prose is judged by
reviewers, not pinned by new tests. An example in a behaviour line is a
suggestion and says so.

A unit has no review-focus section and no `Steps` section. `scan`'s `behaviour`
rule refuses a malformed behaviour line, an id out of sequence, a `B<n>` line
without a `(§…)` citation, a `none` line beside a `B<n>` line, more than one
`none` line, a unit with a `B<n>` line but no DoD `Run` item, and a unit with a
`B<n>` line whose Scope names no test file as a file: a Scope path reads as a
file when its last segment holds a `.`, and as a directory otherwise, so a test
directory alone does not satisfy the rule. A unit with the `none` line needs
neither a `Run` item nor a test file. Its `form` rule refuses a rendered body
whose form differs from its unit's.

A code cite (`path:line`) is evidence, never a requirement. `scan` refuses a
`:<line>` cite on an Interfaces or Produces line, because a consumer would
bind to a line that moves, and warns when a body has more than ten cites into
its own Scope paths.

Lines that decide nothing (`TBD`, `handle edge cases`, `add appropriate
validation`, `write tests for the above`, a Consumes no unit produces) are
refused by `scan`; test or code text pasted into a unit is a transcript, which
the proportion reviewer refuses.

Self-review before `graph`, with the spec in front of you: every section of
the spec's range for this unit that adds or changes behaviour has a behaviour
line, a section that only keeps behaviour or changes only prose has none, and a
unit whose range adds or changes no behaviour has the `none` line; every
behaviour line carries its input or situation, its expected outcome and its
spec section; the names and signatures a later unit consumes are the ones an
earlier unit produces; the body is no longer than the decisions the builder
cannot make alone (compare `scan`'s `ratio` and `fenced_share` to the spec
range).

## 4. Files the helper writes

| File | Written by | Content |
| --- | --- | --- |
| `<handoff id>/handoff_plan.md` | `graph`, `decide` | The store's copy of the plan file; a filed unit's section here is the one the plan file must still carry. |
| `<handoff id>/handoff_units.json` | `graph`, `decide` | The parsed units (interfaces, review focus, decisions with options and answers, `body_sha256` per unit) with waves and predecessors, a per-unit `merge_after` list (the shared-file orders the inbox reads), the `order` (a topological order over blockers and merge orders, the merge order), the edges (`edges` lists both kinds; only the `Blocked by` entries gate readiness under an approval with `rounds`), the critical path. Derived; never hand-edited. |
| `<handoff id>/unit_<id>.md` | `graph`, `decide` | The unit's section plus its issue body as it will be posted, in a four-backtick `markdown` fence under `## Issue body as posted`. Written for unfiled units only; a filed unit's file is frozen. |
| `<handoff id>/handoff_bodies.md` | `graph`, `decide` | Every title, label set and body in creation order, with placeholders `#<U01>` for blockers and `#<tracking>` for the tracking issue. |
| `<handoff id>/state.json` | `graph`, `decide` | `handoff_id`, `repo`, `remote`, `repo_root`, `plan` (the plan file's path), `design`, `units[<id>].body_sha256`, `decisions` (section 5). |
| `<handoff id>/plan/scan/<unit>.json` | `scan` | `bytes`, `fenced_share`, `steps`, `spec_range_bytes`, `ratio`, `warnings[]`: the proportion reviewer's evidence (`steps` counts a 1.3.1 body's `B<n>` lines). A derived report, written without a card. |
| `<handoff id>/decision_comment_<unit>_D<n>.md` | `decide` | For a filed unit only: the comment headed `**Decision D<n>:**` the skill posts on the issue under a `github-write` card. |

A flat 1.0/1.1 store keeps `handoff_plan.md`, `handoff_units.json`, `handoff_bodies.md` and `state.json` at its root and the unit-keyed files (`unit_<id>.md`, `plan/scan/<unit>.json`, `decision_comment_<unit>_D<n>.md`) under `<6 hex>/`.

## 5. The state file

`state.json` holds EGM's handoff state with `plan` (the plan file outside
the store), per unit `body_sha256` (the sha256 of the rendered body with its
placeholders, as filed once the unit is filed), and `decisions`
(`"U03/D1": {answer, by, decided_at}`, `by` being `owner` or
`judges:<id>`). Later skills add `filings[]`, `base_at_start` and
`closed_at`; `graph` starts a fresh state once `closed_at` is set.

## 6. Helper commands

Run every command as one Bash call, `python3 '<HELPER>' <subcommand> ...`,
absolute paths in single quotes, no chaining. `<HELPER>` is
`${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/superegm.py`.

| Command | Writes | What it does |
| --- | --- | --- |
| `graph [--plan P] --runcard C` | the store | Parses the plan under its approval, builds the graph, renders and hashes the unfiled bodies, writes the files above; prints `handoff <id> on <repo>: <n> units, <w> waves`, one `wave <n>: …` line per wave, the `width:` line (`width: none`, or `width: chains <path>: U<a> > U<b> > … > U<n> (after U<b>); …`, every shared-file chain longer than two units with its forcing edge), the critical path and what it wrote. Exit 1 with `graph: <reason>`. |
| `scan [--plan P] [--comment FILE]` | `<handoff id>/plan/scan/<unit>.json` | Prints the numbers table, then one `<rule>: <unit>: <line>` per problem, then `scan: clean` or `scan: <n> problem(s)`; exit 1 on a problem. With `--comment` it scans that file as a comment (the configured `fix_request_mention` may open it). |
| `decide --unit U --decision D<n> (--answer "(x)" \| --default) [--judges ID] --runcard C` | the store, the plan file | Records the answer, one of the item's own options: an unfiled unit's plan line gains `; answer: (x)` and its body is re-rendered; a filed unit keeps its line, body and file and gets the comment file. Exit 1 with `decide: <reason>`. |
