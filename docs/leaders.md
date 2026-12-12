# For engineering leaders

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("For engineering leaders") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## For engineering leaders

SuperEGM is a way to let agents do a large share of the building without giving up the controls you already rely on: a written design, code review, CI, and a human on every merge. What it changes is where people spend their time.

| Concern | What SuperEGM gives you | What it does not give you (yet) |
| --- | --- | --- |
| **Throughput** | Builders work units in parallel (`max_in_flight`), the phases after approval can chain on their own, and the driver keeps waves moving overnight | A measured speed-up. SuperEGM's own builds are the only data so far: one 15-unit wave phase ran about 90 hours |
| **Review cost** | People review a design once, then rule only on the decisions the workflow raises; the inbox asks each in plain words with a recommended answer. Rounds are capped. In one of SuperEGM's own builds, half of 44 owner decisions were answered within about 6 minutes | A total token or money figure per build. The board shows what each unit's builders cost, and the post-mortem shows where the rounds went |
| **Auditability** | A frozen, hashed spec; agent and human work under separate identities in git; every review round, finding, ruling and launch recorded | A tamper-evident log. The store is plain JSON on the owner's machine |
| **Risk** | The agent identity cannot merge, cannot update the base branch and cannot change CI workflows; App tokens last one hour and are never stored | Protection on the machine itself. The unattended driver runs its sessions without permission prompts; give it a dedicated machine and only repositories you would let a session act on alone |
| **Quality** | Spec review before code, test-first plans, a foreman that re-runs the checks, CI on every head, judges for disputes | A defect-escape rate. Nothing here is a benchmark against other tools |
| **Knowledge retention** | Tracks with lineage and closing evidence, a post-mortem per build, a retrospective that turns lessons into edits for the next spec | Measurements for tracks and the sweep, which are new |
| **Vendor exposure** | Runs in Claude Code against GitHub; an optional second vendor on review and judge panels | GitLab or other hosts. With the Astra lane on, specs and diffs go to OpenAI under your Codex account |

**What a senior engineer will ask, answered.**

- *"Isn't this a lot of process for a small change?"* Yes. Use it for features and releases, not one-line fixes. The unit size limits come from evidence: in SuperEGM's first build, unit bodies of 59 to 94 KB took up to 11 builder launches, while a 24 KB, 8-file, 16-step unit merged on its first.
- *"Are the reviewers really independent?"* Of the author's context, always, and that is recorded per dispatch. Of the model vendor, only with the Astra lane on; see [How independent is the review?](practices.md#engineering-practices-enforced-not-suggested).
- *"Is a track a second source of truth next to GitHub issues?"* No. The issue stays the builder's brief and the place you rule. A track is status and lineage, including for work that never had an issue.
- *"Why both a sweep and a drift report?"* They check different things against different evidence; see [Three hygiene tools](tracks-and-sweep.md#three-hygiene-tools-three-jobs).
