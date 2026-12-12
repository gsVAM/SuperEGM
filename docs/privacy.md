<!-- Copyright 2026 Google LLC. SPDX-License-Identifier: Apache-2.0 -->
<!-- Modified by the elephant-goldfish-model Astra fork (gsVAM), 2026: Astra lane section, fork issue tracker. -->
<!-- Modified by SuperEGM (gsVAM), 2026: what SuperEGM sends to GitHub and to OpenAI, the builder account's token, the store and the config keys that bound it; the 1.2.1 statements on instruction files and the visual companion (U50); the head brief's `# Amendments` section listed beside `# Prior round` (U118, L36, 1.3 design section 7); the README's Privacy section moved here word for word as "In short". -->

# SuperEGM data handling

SuperEGM is a set of skills, reviewer instructions and a local helper. It operates no hosted
service, database, analytics client or telemetry endpoint and needs no account of its own. Three
things leave the machine: what the skills write to GitHub, what the Astra lane and the Astra judge
send to OpenAI, and what the host (Claude Code) itself processes under its own terms.

## In short

SuperEGM has no hosted service and sends no telemetry. Three things leave your machine: writes to GitHub (issues, comments, reviews and labels under your login; branches and draft pull requests under the builder identity), the Astra lane's requests to OpenAI when you turn it on, and whatever Claude Code itself sends to its host. `banned_terms` in `.superegm/config.json` is checked against every body and comment before it is written, and the store stays under `artifacts_dir`, never committed.

## Inputs and outputs

The host reads the project files, the spec, the plan file and the review context for the task at
hand; those can contain personal or confidential information. The helper writes the store under
`artifacts_dir` (`.superegm/config.json`), outside the working tree and never committed: unit
files, rendered issue bodies, review rounds and their findings, dispositions and rulings, launch
records, judge panels and verdicts, the journal. Local files persist until the owner deletes
them.

## GitHub

Issue bodies, comments, pull request reviews and labels go to the repository `repo` names, with
its visibility, under the owner's `gh` login; builders push and open draft pull requests under the
builder's GitHub App (`builder.app`), and no token is stored anywhere: `superegm builder-token` mints a one-hour installation token per call from the private key at the path `SUPEREGM_APP_KEY` names (config key `builder.app.private_key_env`), and the builder session can read the key file by that path, so the App must reach this repository alone; the plugin scans no content itself, and GitHub's push protection, where the repository has it, stops a committed token or key.
`banned_terms` in `.superegm/config.json` is
checked against every body and comment before it is written, and a dry run the owner confirms
precedes the filing.

## OpenAI: the Astra lane and the Astra judge

When `config.astra.enabled` is true, one reviewer of a spec, a plan, an integrate review or, with
`config.astra.heads` (default true), every head review of a SuperEGM wave, and one
judge of every panel run through the claudex-loop runner and the Codex CLI, and these leave the
machine to OpenAI under the account `codex login status` reports, on that account's terms: the
whole target (the spec; a unit's body; a question file with its evidence), the review brief the
skill writes (including the standard text and, on a resumed round, the rows of the dispositions
file for Astra's own earlier findings: finding id, final disposition and who ruled, rendered from
`round-<n-1>.json` without quoting any other reviewer), the runner's fixed instructions, any file
the user's OS account can read that Astra opens inside or outside the repository (the read-only
sandbox blocks writes, not reads), and the user's Codex `AGENTS.md` and memories. SuperEGM does
not put the Claude conversation, the Claude reviewers' reports or their dispositions rows in the
brief outside a head review; Astra is told not to open them, but it can read them like any other file in the folder.
Write artifacts outside the repository (the store is `artifacts_dir`) to keep them out of the folder Astra reviews. On a head review the brief
the lane receives is the one the Claude goldfish receive, `r<n>/astra_brief.md`, and it leaves the machine too:
the unit body and the spec range, then
the diff, the CI file, the PR body and the comments (the diff cut at 400 KB), then the `# Amendments` section
(the interface amendments that apply to the unit, each with its text as the owner ruled it, and the spec
corrections the head's launch carried), then the `# Prior round` section:
the finding lines of every reviewer of the last posted round, the Claude reviewers' among them (Astra's own
with their dispositions). From round 2 of a head, the Claude reviewers' findings therefore leave the machine.
Set `"heads": false` under `astra` to keep heads Claude-only.

An instruction file or reference document addressed to `reviewers` or `judges` (config key
`instructions`) goes to the Codex vendor too, through the Astra lane and the `astra` judge: the
brief carries each file's text, and each reference document's bytes up to 262,144 bytes together.
Addressing a file to `builder` or `foreman` alone keeps it out of the brief's instructions section
only: a builder's instructions are part of the prompt of its `claude -p` session, so the host
(Claude Code) processes them under its own terms, and when such a file is changed in a reviewed pull
request, its diff is part of the Astra brief like any other changed file. The `astra` judge is
skipped when `astra.enabled` is false, but a review opened with `--astra on` seats the lane whatever
that key says, so its brief, and the reviewers' instruction files, go to Codex then. Do not address
a file to `reviewers` or `judges` if it must stay off the vendor's side.

Opt out of the lane with `"astra": {"enabled": false}` in `.superegm/config.json`, `codex logout`, or by not
installing claudex-loop; the lane then records `not run` and the review runs Claude-only. Local
copies of each prompt and reply stay under `${TMPDIR:-/tmp}`; delete them when done.

## The visual companion

The brainstorm's visual companion is a local server that binds `127.0.0.1` and serves only with
its `?key=` token, and only after the owner says yes. Nothing the visual companion shows leaves
the machine.

## Builders and goldfish

A builder session runs headless under the empty builder profile with the issue body, the orders
and the rulings as its prompt; its exit and its pull request are the record. A goldfish or judge
is dispatched through an adapter with `omitClaudeMd: true`, and each dispatch records whether it
saw anything besides its brief (`clean` or `exposed:<what>`).

## Questions

Use the [issue tracker](https://github.com/gsVAM/superegm/issues). Do not include credentials,
private documents or personal data in public reports. This notice describes the plugin's data
flow; it does not replace the privacy policies of the host or the services the owner invokes.
