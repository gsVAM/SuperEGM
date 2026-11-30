---
name: sweep
license: Apache-2.0
effects: external
effect_kinds: [state-store]
disable-model-invocation: true
description: Gathers the repository's stale-looking TODOs, specs and rules lines at HEAD, has goldfish check each against the code, and reports what is stale and what is unsure.
---

<!-- Added by SuperEGM (gsVAM), 2026: the sweep skill (1.3 design sections 5.1 to 5.3) (U117). -->

# Sweep

In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.

    /superegm:sweep [--max <n>]

The owner types it to find what the repository still says that the code no longer does: TODO lines, specs that were never
approved, rules-file lines naming paths that are gone. The helper gathers the candidates at `HEAD` and the evidence the
checker cannot; one `superegm:sweeper` goldfish per batch checks each candidate against the code; the report is the
owner's to act on. `--max <n>` is the number of candidates to keep, the oldest first; without it the helper's default
applies.

`superegm` below stands for `python3 '${CLAUDE_PLUGIN_ROOT}/skills/plan/scripts/superegm.py'`, one Bash call per
command, run from the target repository, absolute paths in single quotes, nothing chained. The store is `artifacts_dir`
in `.superegm/config.json`; the sweep file is `<artifacts_dir>/sweep/<sweep id>.json`, with the keys `candidates` and
`answers`, and the helper writes it, never this skill.

## Step 1: the card and the candidates

1. Open the card on the store: `superegm runcard open --skill sweep --artifact store`; it prints `<card>`.
2. Run `superegm sweep candidates [--max <n>] --runcard '<card>'`, passing the owner's `--max <n>` when the owner gave
   one. Line 1 of its output is the sweep id, `<YYYYMMDD>-<n>`, then come the candidate count, the cut and the total. On
   exit 1 show its message, close the card (Step 6) and stop.
3. Tell the owner the dispatch count: one `superegm:sweeper` per batch of up to 20 candidates, so the candidate count
   divided by 20, rounded up, and the cut line as the helper printed it. Ask once whether to go on. If the owner declines,
   or the count is 0, dispatch no sweeper, make no worktree (no worktree added), close the card (Step 6) and stop.

## Step 2: the `HEAD` worktree

Add a detached worktree of `HEAD` under `${TMPDIR:-/tmp}`, so the sweepers read the committed code and never the owner's
working tree:

    git worktree add --detach "${TMPDIR:-/tmp}/superegm-sweep-<sweep id>" HEAD

Its path is `<worktree>` below. The batches' answers files go beside the worktree, never inside it:
`${TMPDIR:-/tmp}/superegm-sweep-<sweep id>-<k>.txt` for batch `k`.

## Step 3: the batches

Cut the candidate ids of the sweep file's `candidates` key, in order, into batches of up to 20. For each batch, dispatch
one `superegm:sweeper` on `reviewers.model` at `reviewers.effort` (`.superegm/config.json`; `SUPEREGM_GOLDFISH_MODEL` and
`SUPEREGM_GOLDFISH_EFFORT` override them for the session, and `inherit` passes nothing, as the review dispatches do).
The prompt names the worktree's path, the sweep file's path and the batch's candidate ids, and nothing else. The batches
may be dispatched together.

A sweeper's reply is one line per candidate, `<candidate id> | stale|still true|unsure | <evidence>`, then a closing
`saw:` line. For each reply:

1. Write its lines before the `saw:` line, answer lines only, to the batch's answers file beside the worktree; the `saw:`
   line is never in it. A reply that has no `saw:` line is recorded as exposed.
2. Isolation is `clean` when the `saw:` line says `saw: none`, otherwise `exposed:<what the saw: line names>`.
3. Record it: `superegm sweep record --sweep '<sweep id>' --answers '<answers file>' --isolation '<clean|exposed:…>'
   --runcard '<card>'`.

**A refusal.** `sweep record` refuses a whole batch for any bad line and records nothing, naming every bad line as
`line <n>: …`.

- A refusal that names answer lines: dispatch that batch once more, with the same prompt, and record its reply the same
  way. On a second refusal, the skill drops the lines the refusal names and records the rest again, until `sweep record`
  accepts: write the answers file again without the lines the refusal names (by their line numbers in the file just
  recorded) and run the same `sweep record`. Each dropped candidate stays unanswered.
- A refusal that names no answer line (a run card or `--answers` refusal): the sweep ends. Remove the worktree (Step 4),
  close the card (Step 6), show the refusal, and stop.

## Step 4: remove the worktree

When every batch is recorded, or the sweep ends: `git worktree remove "${TMPDIR:-/tmp}/superegm-sweep-<sweep id>"`.

## Step 5: the report

Read the sweep file's `candidates` and `answers` (`answers` is keyed by candidate id, each with `verdict` and `evidence`).
Show the owner:

1. The `stale` rows, grouped by file, each with its line, its text, the sweeper's evidence and a suggested change by its
   source: for a TODO, delete the TODO or update the line when the work is half done; for a rules-file line, update the
   line; for a spec, mark the spec abandoned or file its approval.
2. Then the `unsure` rows, with the sweeper's evidence, so the owner may look.
3. The counts: `still true` rows are counted, not listed, and so are the candidates left unanswered by a refusal or a
   dropped line; the isolation of each batch that was `exposed`, with what it saw.

The helper has also written `<artifacts_dir>/sweep/<sweep id>.md`, the same table; name its path.

## Step 6: close the card

`superegm runcard close '<card>'`, on every path out: after the report, after a decline or an empty sweep, after a
refusal that ended it.

## What it never does

The sweep changes nothing in the repository: it prints its suggestions and ends. It makes no edit, deletion, commit or
push, and opens, edits, comments on or closes no issue or pull request; whatever the owner decides to do with a stale row
is the owner's, typed afterwards. The helper is the store's only writer, and the only scratch the skill makes is the
`HEAD` worktree and the answers files under `${TMPDIR:-/tmp}`, the worktree removed before the report.
