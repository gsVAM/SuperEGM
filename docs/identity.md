# Human work and agent work

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Human work and agent work, kept apart") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Human work and agent work, kept apart

Every commit a builder makes and every pull request it opens is made under the **SuperEGM GitHub App**, as `<slug>[bot]`, never under your account. Your own commits, your approvals and your merges stay under yours. Six months from now, `git log` still tells you which lines an agent wrote and which a person did.

```mermaid
flowchart LR
  subgraph H["Your GitHub login"]
    O1["Brainstorm and approve the spec"]
    O2["Issues, review comments, rulings"]
    O3["Merge"]
  end
  subgraph AG["GitHub App: slug bot"]
    B1["Builder commits, test first"]
    B2["Builder branches, superegm/**"]
    B3["Draft pull requests"]
  end
  B1 --> B2 --> B3
  B3 -->|clean head| O3
  O3 --> BASE["Base branch"]
  B2 -.->|ruleset refuses| BASE
  classDef human fill:#fde68a,stroke:#b45309,color:#1f2937
  class O1,O2,O3 human
```

| | Agent work | Human work |
| --- | --- | --- |
| **Identity** | `<slug>[bot]`, the SuperEGM GitHub App | Your `gh` login |
| **Credential** | A one-hour installation token, minted per `gh` call by `superegm builder-token` from the App's private key; no token is stored | Your own |
| **Commits** | The builder's git author and committer, on `superegm/**` branches | Your commits and the approval commit |
| **Pull requests** | Draft, opened by the App | Merged by you |
| **Base branch** | Refused by the repository ruleset | Only `config.owners` may update it |
| **Workflows** | No Workflows permission, so a builder cannot change the CI that judges it | Yours to change |

The issue bodies, comments, reviews and labels the plugin writes go under your `gh` login, because it acts for you there; the builder identity is for code. There is one builder identity per repository, and `launch` refuses to start a builder until the base branch is protected against it.

This is visible in SuperEGM's own history: when this README was written, 181 of the last 200 commits on `main` were by `superegm-builder[bot]`, and the other 19 were the owner's own commits and merges.

**For a leader, this is the audit trail.** You can answer "what share of this release did agents write?", "who approved this design?" and "did a human merge every change?" from git and GitHub alone, without trusting a tool's own report. The boundary is enforced by GitHub, not by the agent's good behaviour: the agent identity cannot merge, cannot push to the base branch and cannot rewrite CI.
