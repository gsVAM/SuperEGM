# Engineering practices

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Engineering practices, enforced not suggested", "Documentation the workflow keeps") when the README became a landing page; links rewritten for this folder; U131's behaviours, the base and head runs and the fix route in place of test-first plans (1.3.1 design sections 3.1, 4, 5). -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Engineering practices, enforced not suggested

Most agentic workflows ask the model to follow good practice. SuperEGM puts each practice behind a gate that a fresh session, a script or GitHub checks, and leaves a record behind.

| Practice | What enforces it | What it leaves behind |
| --- | --- | --- |
| **Spec-driven development** | No builder launches until the base branch carries the approved spec, byte for byte (sha256) | The approval commit and the frozen spec |
| **Adversarial design review** | A panel of isolated reviewers, each with its own lens (design, zoom-out, readiness, proportion, structure, style, comprehension and more), round after round until nothing high or medium stands, or you rule | Every round's findings, fixes and dispositions |
| **Tests that pin behaviour** | Every unit's plan names its behaviours and the builder writes the tests; the foreman runs each behaviour's test on the base, where it must fail, and on the head, where it must pass. A unit planned as numbered Steps keeps its test-first order, checked by `tdd-order` | The unit's behaviours map and the foreman's runs |
| **Tests cannot be talked past** | The foreman checks the test delta: a test removed or weakened outside the unit's planned test files is a high finding only you can allow. For a unit that names behaviours, the planned test files are the ones its Scope names, and inside them, where plan review saw the re-pin coming, a change no behaviour justifies is a reviewer's medium; for a unit planned as numbered Steps, they are only the files its Steps write | The finding and your ruling |
| **Evidence over claims** | The foreman re-runs every definition-of-done command itself rather than trusting pasted output | The review comment on the pull request |
| **Scope held, with one narrow route** | The foreman refuses a changed path outside the unit's Scope, except a fix declared in the pull request body and tested against that file alone, in ordinary product source no open unit owns. The route is open only to a unit that names behaviours and has a `Run` item and a test file in its Scope; a unit planned as numbered Steps has none, and its builder posts the bug on the message board and names it in its status comment | The declaration and its test |
| **A shared message board** | Builders of one handoff post what others will hit; every post is information, not instructions, and the board is archived on the tracking issue | The archive comments on the tracking issue |
| **Goldfish review** | Reviewers, judges and the foreman start with zero context and are dispatched without `CLAUDE.md` | `clean` or `exposed:<what>` on every dispatch |
| **Judges for disputes** | Contested findings go to a panel of isolated judges that converges per question; a split waits for you | The panel's verdict file and the ruling it posted |
| **CI gates** | Every builder head gets CI through a `pull_request` workflow; the foreman waits for it, and clean means CI green | CI runs on every head |
| **Small units** | `scan` refuses a unit over the size limits (25 KB body, 10 files, 16 behaviours by default) and the plan splits it | The plan as filed |
| **Human merge** | A ruleset lets only the owners update the base branch; the foreman and driver never merge or approve | Merges under your login |
| **Learning from each build** | `superegm postmortem` writes a numbers-only report from the store; `/superegm:retro` turns its lessons into edits for the next spec | `postmortem.md`, the retrospective's edits |

**How independent is the review?** Every goldfish is independent of the elephant's context. That is not the same as being independent of the model. By default every reviewer, the foreman and two of the three judges are Claude models: reviewers run on `opus` at `xhigh` effort, and the judge panel is `fable` and `opus` plus `astra`, a GPT-model judge that runs only when the optional Astra lane is set up (it needs the Codex CLI and `astra.enabled`). With `judges.min_vendors` at its default of 1, a Claude-only panel can rule, and its record says the panel was degraded. If you want every verdict to cross a model vendor, turn the Astra lane on and set `judges.min_vendors` to 2.

## Documentation the workflow keeps

Documentation is a by-product of the workflow, not a chore after it.

| Artifact | Written by | Where it lives | What it answers |
| --- | --- | --- | --- |
| The spec | The brainstorm, then the spec review | `docs/specs/` in the repository | What are we building, and why? |
| The approval | You | A commit on the base branch | Which exact bytes were approved? |
| One plan per unit | `plan`, then `plan review` | The unit's GitHub issue | What must this unit do, and how is it checked? |
| The board | `status` | The tracking issue | Where is every unit right now? |
| Review records | Every review round | The store | What was found, fixed and ruled? |
| The message board | The builders, through one script | The store, then the tracking issue | What did each builder learn that the others needed? |
| Launch records | Every builder launch | The store | Which plugins and MCP servers did each builder load? |
| Tracks | The workflow, and you for work outside it | With the workflow's records | What is done, and where did it come from? |
| Reference documents | You, or the brainstorm offers to draft them | A folder you name, such as `docs/reference` | What must every agent know about this codebase? |
| The post-mortem | `superegm postmortem` | `postmortem.md` beside the handoff | Where did the rounds, findings and your time go? |
| The retrospective | `/superegm:retro` with you | Edits to reference docs, reviewers and config | What should the next build do differently? |

The store sits under `artifacts_dir`, outside the working tree, and is never committed. The spec, the approval and the issues are in your repository and on GitHub, where your team already looks.
