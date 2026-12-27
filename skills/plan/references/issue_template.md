<!-- Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0.
Added by the elephant-goldfish-model Astra fork (gsVAM), 2026. -->
<!-- Modified by SuperEGM (gsVAM), 2026: the section 9.1 body layout and markers replace EGM's template; the per-handoff scan path (U32); the `{{tier}}` placeholder (U33); amendment 9's warning values (U29); the `units.*` limits in place of the bytes warning (U42); the `{{shared}}` words `merges after` / `merges before` (U65); the default layout `graph` renders a 1.3.1 unit through, the `{{behaviours}}` placeholder and the template check by form (U122, 1.3.1 design sections 3.2 and 3.3). -->

# The issue body

Every unit issue is rendered in this layout (the default built into
`scripts/superegm/graph.py` as `BODY_TEMPLATE_BEHAVIOURS`; a repository
overrides it with `issue_template` in `.superegm/config.json`, a file that must
start with the marker line and use every placeholder below). The plan's
section 1 names the layout in use. No run card, no model name and no reviewer
name appears in any GitHub text; those stay in the store.

## Default layout

```markdown
<!-- superegm:handoff={{handoff_id}} unit={{unit_id}} spec={{spec_sha256}} -->
# {{unit_id}} — {{title}}
Spec: `{{spec}}` @ {{sha7}} · `{{design}}`

## Objective
{{objective}}

## Interfaces
{{interfaces}}

## Definition of done
{{dod}}

## Global constraints
{{global_constraints}}

## Behaviours
{{behaviours}}

## Decide before build
{{decisions}}

## Scope, order and risk
Scope: {{scope}} · Blocked by: {{blocked_by}} · Shared files: {{shared}} · Risk: {{risk}} · Size: {{size}} · Tier: {{tier}}
Branch: `{{branch}}` · Part of #{{tracking}}
```

The first three lines fit one phone screen; the first line is the
idempotency marker. It stays in the raw body, is invisible when rendered, and
lets a rerun of `apply` find the issue instead of creating it twice.

## Placeholders

| Placeholder | Value |
| --- | --- |
| `{{handoff_id}}`, `{{unit_id}}`, `{{spec_sha256}}` | The handoff id of the approval, the unit id, the approved spec's sha256 (`graph` refuses when no approval matches it). |
| `{{title}}` | The unit's title (the issue title is `<unit id>: <title>`). |
| `{{spec}}`, `{{sha7}}` | The spec's path relative to the repository root and the first seven hex of its sha256. |
| `{{design}}` | The unit's Design range, `path:start-end (heading)`. |
| `{{objective}}` | The objective sentence. |
| `{{interfaces}}` | The unit's `- Consumes: …` and `- Produces: …` lines, verbatim. |
| `{{dod}}` | The definition of done as a numbered list, `1. item`; numbered lists only, no checklists. |
| `{{global_constraints}}` | The plan's `## Global constraints` lines, verbatim, in every body. |
| `{{behaviours}}` | The unit's `Behaviours` lines, verbatim: the `- B<n>:` lines, or the one `- none:` line. |
| `{{decisions}}` | The `Decide before build` lines, verbatim, with `; answer: (x)` once an unfiled unit's item is decided. |
| `{{scope}}` | The Scope paths cell, `` `path` (action) `` comma-separated. |
| `{{blocked_by}}` | `#<n>` of each blocker (a placeholder `#<U01>` until `apply` fills the number; blockers exist by then because issues are created in topological order), or `none`. |
| `{{shared}}` | The shared-file items, `after` references as `#<n>`, `before` references as the unit id and title (that issue does not exist yet when this body is posted), or `none`. The words are `merges after` / `merges before` for a handoff whose approval carries `rounds`, and `after` / `before` for one approved under 1.2.0. |
| `{{risk}}`, `{{size}}` | From the unit. |
| `{{tier}}` | The unit's tier, `doable` when the section has no `Tier:` row. |
| `{{branch}}` | `superegm/<handoff id>/<unit id>`: the branch the builder pushes and `status` recognises. |
| `{{tracking}}` | The tracking issue's number (`<tracking>` until `apply`). |

A repository `issue_template` written before 1.2 lacks `{{tier}}`: its next `graph --plan` refuses it with `issue template lacks {{tier}}` until the line gains one.

A repository `issue_template` is checked against the form of the units it
renders. A template that renders a 1.3.1 unit must hold `{{behaviours}}` and
need not hold `{{review_focus}}` or `{{steps}}`; a template that lacks
`{{behaviours}}` is refused with `issue template lacks {{behaviours}}`, naming the placeholder. A
template that renders a 1.3.0 unit (one planned with a `Steps` section) is
checked as in 1.3, so an existing template keeps working for a 1.3.0 plan. In a
template that serves both forms, `{{steps}}` and `{{review_focus}}` render
empty for a 1.3.1 unit and `{{behaviours}}` renders empty for a 1.3.0 unit.
`scan` refuses a rendered body whose form differs from its plan unit's form, a
template that puts `{{behaviours}}` under another heading for one.

`body_sha256` in `handoff_units.json` and `state.json` is the sha256 of this
rendered text with its `#<U01>` and `#<tracking>` placeholders, as EGM hashes
it: `apply` re-checks that hash and rewrites the placeholders as it creates
the issues; `verify` re-substitutes and compares normalised text.

## The tracking issue

The tracking issue (title from `tracking_issue_title`, default `Build:
<design title>`; labels `superegm:tracking` and the handoff label) carries
the marker `<!-- superegm:handoff=<id> unit=tracking spec=<spec sha256> -->`,
the design reference, the wave table (unit ids and titles, never numbers,
since the units do not exist yet), the critical path and the shared files.
Every unit issue is added as its sub-issue.

## Limits the scan enforces

A body over 49,152 bytes is refused with "split it". `scan` refuses an unfiled
unit over `units.max_body_kb`, `units.max_files` or `units.max_steps` (which caps a unit's `B<n>` lines), naming the
unit, the limit and the value, and warns, without blocking, when a body passes
ten behaviours or a fenced share of 0.40 (amendment 9's values);
the numbers go to `<handoff id>/plan/scan/<unit>.json` (a flat 1.0/1.1 store keeps `<6 hex>/`) for the proportion
reviewer. No checklist item, no placeholder line (`TBD`, `handle edge cases`,
`add appropriate validation`, `write tests for the above`), no Consumes no
sibling produces or whose producer is not a blocker, global constraints
present, and the `behaviour` rule held: every behaviour line well formed, in
sequence and cited to the spec, and, for a unit with a `B<n>` line, a `Run` item in its definition of done and a test file in its Scope
(a Scope path reads as a file when its last segment holds a `.`); a unit with
the `- none:` line needs neither; every blocking
decision answered. No banned term and no bare `@name` anywhere in the text,
code spans and fenced blocks included, because the scan is not code-aware;
no merge markers. A mention that legitimately belongs in a body is listed in
`allowed_mentions` in `.superegm/config.json` as the exact token GitHub would
resolve (for example `@types/node`; `@acme` does not cover the team
`@acme/release`). The configured `fix_request_mention` is allowed only on the
first line of a comment, never in a body.
