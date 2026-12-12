# Memory and context

<!-- Modified by SuperEGM (gsVAM), 2026: moved word for word out of README.md ("Memory and context: the elephant and the goldfish") when the README became a landing page; links rewritten for this folder. -->

[← SuperEGM](../README.md) · [All documentation](../README.md#documentation)

## Memory and context: the elephant and the goldfish

The split between the elephant and the goldfish is the whole design, and so is what crosses it.

```mermaid
flowchart LR
  subgraph E["Elephant: your session"]
    M["Conversation, decisions,<br/>project memory"]
  end
  subgraph A["What crosses over"]
    S["The frozen spec"]
    I["The unit's issue"]
    D["The diff and CI result"]
    R["Pinned instructions<br/>and reference docs"]
  end
  subgraph G["Goldfish: fresh every time"]
    RV["Reviewers"]
    J["Judges"]
    FM["Foreman"]
    B["Builder"]
  end
  M --> S
  M --> I
  S --> RV
  S --> J
  I --> B
  D --> FM
  R --> B
  R --> RV
  R --> FM
  R --> J
```

The conversation itself never crosses. Each goldfish gets the artifact it judges or builds, and nothing else.

| Session | What it remembers | What it is given | What it never sees |
| --- | --- | --- | --- |
| Elephant (you and your Claude Code session) | Everything | Everything | Nothing is hidden from it, which is the problem |
| Spec and plan reviewers | Nothing | The artifact, the standards for its kind, and from round 2 the last round's findings with the fixes marked | Your conversation, your `CLAUDE.md` |
| Builder | Nothing at launch; a later fix round resumes its own earlier session | Its issue, its orders, the rulings on its issue, pinned instructions | Your planning conversation, your profile's hooks, plugins and servers (organisation-managed plugins and hooks still run inside it) |
| Foreman | Nothing | The pull request head, CI's result, the unit's definition of done | Your conversation |
| Judges | Nothing | One question and its evidence | Your conversation |

**Isolation is recorded, not assumed.** Goldfish are dispatched with `omitClaudeMd: true`, and every dispatch record carries what the goldfish reported seeing: `clean`, or `exposed:<what>` when something leaked in. A builder runs in its own empty profile with `--strict-mcp-config`, so it loads the plugins and MCP servers you list for builders, and each launch records them. The exception is managed settings: organisation-managed plugins and hooks apply whatever `--setting-sources` says, so they run inside every builder; the launch records them and `superegm doctor`'s `managed:` line names them.

**Memory that outlives the session.** The elephant's memory is not only its context window. Every handoff keeps a store outside your working tree: the journal, every review round and finding, every ruling, every launch, and the board. A new session, or a new owner, reads the store rather than a transcript. Tracks add the last piece: what is finished, why, and where it came from.

**Context that is pinned, not pasted.** The `instructions` list in `.superegm/config.json` routes repository rules files to builders, the foreman, reviewers and judges. A folder of reference documents (`{"dir": "docs/reference", ...}`, at most 50 files) is given as an index, read when the work touches it. Both are frozen at approval by blob sha and recorded on every dispatch, so you can tell exactly which version of which rule an agent saw.
