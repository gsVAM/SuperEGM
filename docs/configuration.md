# Configuration

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Configuration") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Configuration

Everything SuperEGM needs to know about a repository lives in one file, `.superegm/config.json`, at the repository root and committed with your code, so every session and every builder reads the same rules.

**You do not write it from scratch.** The first typed skill runs `superegm init` when the file is missing: it writes the file with every key at its default, fills in `repo`, `base`, `artifacts_dir` and `owners` from your checkout and your `gh` login, and prints the by-hand setup steps. Then you edit the few keys your project needs. An unknown key is refused rather than ignored, so a typo shows up at once.

**The keys most projects change.** An excerpt, not a whole file; every other key keeps its default:

```json
{
  "owners": ["your-login"],
  "mode": "normal",
  "max_in_flight": 5,
  "builder": {
    "profile_dir": "~/.superegm/builder-profile",
    "app": {"app_id": 123456, "slug": "my-builder", "private_key_env": "SUPEREGM_APP_KEY"},
    "allowed_tools": ["Read", "Edit", "Write", "Glob", "Grep", "Bash(git add:*)", "Bash(git commit:*)", "Bash(pytest:*)"],
    "plugins": [],
    "mcp": {}
  },
  "instructions": [
    {"file": "CLAUDE.md", "to": ["builder", "foreman", "reviewers"]},
    {"dir": "docs/reference", "to": ["builder", "reviewers"]}
  ],
  "review": {"rounds": 3},
  "astra": {"enabled": false},
  "driver": {"chain": false}
}
```

| You want to | Set |
| --- | --- |
| Say who may merge | `owners`: the GitHub logins allowed to update the base branch; `owner_team` if a team's bypass is allowed |
| Connect the builders' GitHub App | `builder.app`: its ID, its slug, and the name of the environment variable that holds the private key's path (never the key itself) |
| Let builders run your test command, linters or tools | `builder.allowed_tools`, as Claude Code allow rules: `Bash(npm test:*)`, `Bash(make lint:*)`; plugins in `builder.plugins`, MCP servers in `builder.mcp` (`superegm builder-setup` copies them from your own setup) |
| Give agents your rules files and reference docs | `instructions`: each file or folder, and which roles get it (`builder`, `foreman`, `reviewers`, `judges`) |
| Choose models and effort | `builder.model` and `builder.effort` for ordinary units, `builder.tiers` for `difficult` and `easy` ones, `reviewers.model` and `reviewers.effort` for the review panels |
| Change who reviews | `reviewers.spec`, `.plan`, `.head`, `.integrate`; add your own with a file in `.superegm/reviewers/` |
| Run more or fewer builders at once | `max_in_flight` |
| Cap review rounds | `review.rounds` (1 to 10; a spec can set its own with a `Rounds:` line) |
| Let the judges rule instead of you | `mode`: `leavemealone` |
| Add the second-vendor reviewer | `astra.enabled`: `true`, with claudex-loop installed and Codex logged in |
| Let approved work move through the phases on its own | `driver.chain`: `true`, with the driver installed |
| Keep words or names out of everything posted to GitHub | `banned_terms`: regular expressions checked against every issue, comment and review before it is written |

**When a change takes effect.** Most keys are read each time a command runs. A few are frozen when a spec is approved, so that a build runs under the rules it was approved with: `mode`, the round cap, the `instructions` files (by their exact contents) and your custom reviewer files. A change to those reaches the next approved spec, not one already building. `driver.chain` is always read live.

**Check it.** Run `superegm doctor` after any change: one line per prerequisite, `ok` or exactly what `launch` would refuse, plus the model and effort of every role. `superegm doctor --probe` also starts one builder-shaped session, so a missing tool permission or MCP login shows up before a real builder hits it.

The full reference, with every key, its default and its rule, is [`skills/plan/references/handoff_config.md`](../skills/plan/references/handoff_config.md).
