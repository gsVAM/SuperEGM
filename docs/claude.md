<!--
Copyright 2026 Google LLC.
SPDX-License-Identifier: Apache-2.0
-->
<!-- Modified by the elephant-goldfish-model Astra fork (gsVAM), 2026: fork install commands, Astra lane section, panel stage order. -->
<!-- Modified by SuperEGM (gsVAM), 2026: the platform facts of design section 4 in SuperEGM's names; EGM's install, stage, review-orchestrator and environment-variable text removed; the Astra head lane's foreground exception (U17); the store layout of one directory per handoff (U20); the 1.2 docs sweep: the driver role, the fleet, the builder's plugins, servers and effort, the accept below the cap and agent teams (U29); the 1.2.1 docs sweep: repository instructions, the chain and the inbox's answers in words (U50); the 1.3 docs: the sweeper adapter, the builder's `superegm-push` and what reaches its prompt, doctor's `managed:` line, the plan PR's `--admin` merge, tracks, the sweep and the retro (U118, 1.3 design section 7); the message board's hooks, the probed platform fact (U126, 1.3.1 design section 6.3); U131's message board: the `superegm-messages` script and its allow-list entry, `messages.jsonl` and its archive, the prompt's `# Message board` section and doctor's `board hooks:` line (1.3.1 design sections 6.1 to 6.4). -->


# Claude Code: the platform facts

Everything below was established by live probes of Claude Code (2.1.271 or later) and is what
the skills and the helper rely on; do not re-derive it in a session.

## Adapters and isolation

- Every goldfish and every judge is dispatched with the Agent tool through its own adapter in
  `.claude-plugin/agents/` (`superegm:design`, `superegm:zoom-out`, `superegm:readiness`,
  `superegm:change-review`, …, `superegm:judge`). The adapter sets `omitClaudeMd: true`,
  `model: inherit` and the read-only tools `[Read, Grep, Glob]`, and reads its persona from
  `${CLAUDE_PLUGIN_ROOT}/agents/<id>.md`. `omitClaudeMd` tracks the agent definition, never the
  name, while agent teams are off: an adapter subagent does not load `CLAUDE.md` or the memory
  index. With `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` set, a named call in an interactive session
  is a team-mode member, to which `omitClaudeMd` is not applied (under `-p` a named call stays a
  subagent, to which it is); so every goldfish is dispatched without `name`. A reviewer spawned
  any other way loads `CLAUDE.md` and is not a goldfish.
- `name` on the Agent tool makes an agent addressable and resumable; while agent teams are off it
  is not a distinct kind of agent. Several agents may be dispatched in one message and run
  concurrently in the foreground; their returns arrive together.
- The agent-teams facts (team mode, the brainstorm's `--team`) are in `skills/using-superegm/references/claude-code-tools.md`.
- SessionStart hooks run for sessions, not for Agent-tool subagents, so this plugin's hook never
  reaches a goldfish. **SubagentStart hooks in the owner's own profile do reach adapter
  subagents**; the plugin cannot suppress them. Every dispatch is therefore recorded as `clean`
  or `exposed:<what>` from the goldfish's own `saw:` line, and the owner runs reviews from a
  profile without SubagentStart hooks.
- The foreman (`superegm:foreman`, tools `[Agent, Bash, Read, Grep, Glob]`, `omitClaudeMd: true`)
  is a **per-unit elephant**: it carries one unit's context across rounds and dispatches that
  head's goldfish, which stay zero-context and read-only. Goldfish never spawn; a builder never
  spawns unless `config.builder.allowed_tools` carries `Agent` (the owner's opt-in, below); a
  foreman dispatches goldfish and nothing else.
- The sweep's checker is `superegm:sweeper` (tools `[Read, Grep, Glob]`, `omitClaudeMd: true`), dispatched
  by `/superegm:sweep` once per batch of up to 20 candidates on `config.reviewers.model` at
  `config.reviewers.effort`, as a review goldfish is. Its prompt names the batch's candidate ids, the
  sweep file's path and the path of a detached, hook-free worktree of `HEAD`, and it reads only those. It
  answers one line per candidate, `<candidate id> | stale|still true|unsure | <evidence>`, and ends with a
  `saw:` line naming any injected hook output or instruction-file text (`saw: none` when nothing else
  reached it), which the skill records as the batch's isolation, `clean` or `exposed:<what>`.
- A per-dispatch `model` override on a `model: inherit` adapter is honoured; `effort` is passed
  only where the Agent tool offers it. The panel goldfish run on `config.reviewers.model` at
  `config.reviewers.effort` (`opus` / `xhigh` by default, passed on each dispatch as the adapter's
  override); `SUPEREGM_GOLDFISH_MODEL` and `SUPEREGM_GOLDFISH_EFFORT`, when set, override those for
  the session and never reach a judge, `inherit` meaning pass nothing
  (`skills/review-spec/references/review_loop.md`); each record keeps the requested and the
  effective pair. The judges run on their member's model and effort (`judges.members`: `fable` at
  `xhigh`, `astra` at `xhigh`, `opus` at `max`), the foreman's Astra lane at `astra.heads_effort`
  (`high`), the elephant's Astra lanes at `astra.effort`; `doctor` prints one `model:` line per role.

## Background commands

A Bash background command dies with the agent that started it: a subagent's background command
is killed when that subagent gives its final response, while one started from the main
conversation keeps running across turns. So builders, `status --wait` and the Astra runner are
launched by the elephant from the main conversation, never by a subagent that then returns; the
foreman prepares, this session runs. The one exception is the Astra lane on a head review
(`astra.enabled` and `astra.heads`): the foreman runs the runner as one bounded foreground Bash
call (`--timeout 540` under a 600000 ms limit) and waits for it, so nothing outlives the foreman.

## Headless sessions: builders and goldfish

- `claude -p` takes the prompt as text (`claude -p "$(cat <file>)"`); `--output-format json`
  writes one result object; `--permission-mode` takes `acceptEdits` or `bypassPermissions`;
  `--allowedTools` entries are tool names or the one prefix form `Bash(<prefix>:*)`, which
  matches on the command's text and cannot exclude a refspec; a headless session with no `Skill`
  entry invokes no skill; `--setting-sources user` loads the builder profile's settings only, never
  the target repository's project settings or its SessionStart hooks. `launch-builder` writes the
  whole command line; `record-launch` records it and, later, its exit.
- Headless sessions SuperEGM starts set `SUPEREGM_ROLE` to `builder` or `goldfish` and
  `SUPEREGM_RUNCARD` to the run card they run under; the session hook prints nothing for those
  roles. The third role is the driver's: a `driver tick` launches its `wave` (or, with `driver.chain` true, its next phase's)
  session with `SUPEREGM_ROLE=driver`, and the hook prints its text for it as for any role but
  `builder` and `goldfish`.
- A builder launch loads the plugins of `config.builder.plugins` with one `--plugin-dir` each
  (each resolved to its `user`-scope entry in the elephant profile's `plugins/installed_plugins.json`)
  and the servers of `config.builder.mcp`, written to `launches/<unit>_r<n>_mcp.json`, with `--mcp-config <that file> --strict-mcp-config`,
  which loads that file's servers and no other configuration's; the record of the plugins, their
  hook events, the managed plugins, the managed hook events and the server names is `launches/<unit>_r<n>_plugins.json`.
  Managed settings (the profile's `remote-settings.json`, which an organisation's policy syncs) apply
  whatever `--setting-sources` says, so the hooks they hold run inside every builder; the owner cannot
  remove them, so `superegm doctor` prints one informational `managed:` line, right after `plugins:`,
  naming the managed plugins and hook events, and its exit is unchanged.
  The launched environment carries `ENABLE_CLAUDEAI_MCP_SERVERS=false`, belt and braces over the
  builder profile's `settings.json`, which holds `syncClaudeAiPlugins` false and must hold `disableClaudeAiConnectors` true.
- A builder's model and effort come from its tier (`builder.tiers`, or `builder.model` and
  `builder.effort` for a doable unit); the effort is passed as `--effort <level>`, the session flag `-p` honours,
  and `CLAUDE_CODE_EFFORT_LEVEL`, which would beat the flag, is unset in the launched environment.
- The builder profile (`config.builder.profile_dir`) is created empty by the owner, with no
  plugins, no `CLAUDE.md`, no hooks (a `settings.json` with a `hooks` key), no `skills/` or
  `commands/` directory, and a `settings.json` with `disableClaudeAiConnectors` set to true; each
  plugin of `config.builder.plugins` needs a `user` entry in the elephant profile and must not be
  managed in the builder profile; `launch-builder` and `superegm doctor` refuse otherwise. The builder's allow-list is
  `config.builder.allowed_tools`; a bare `Skill` and an unrestricted `Bash` are refused. `Agent`
  is the owner's opt-in (absent from the default list): with it, the builder may spawn the
  platform's default subagents, each under the builder's own allow-list and at the builder's model
  unless the call names one, and the orders budget them at `builder.max_subagent_calls` (12), a
  budget the orders state and the helper does not enforce.
- `gh` acts as the account whose token `GH_TOKEN` holds; `git push` does so only over an HTTPS
  remote with `gh` as the credential helper, which `launch-builder` passes in the launched
  command's environment (the App's one-hour token, minted per call as the README's
  "Before the first run" step 1 sets up), never written to the shared git config. Every
  `gh` command a skill runs is prefixed `GH_HOST=github.com`, and the helper pins the same host on
  its own calls: an inherited `GH_HOST` would otherwise send a comment or a review to an
  enterprise server nothing approved.
- The builder holds no token (`builder.app`): `launch-builder` writes `launches/<unit>_r<n>_bin/` outside the repository, holding `superegm-token` (a fresh one-hour token on stdout, `superegm builder-token` with the repo, app id and key variable baked in) and a `gh` shim that mints per call and execs the real `gh` by the absolute path resolved at launch, failing closed when the mint fails.
  The launched `GH_TOKEN` is the sentinel `superegm-no-token` (no token: the shim overrides it, and a real `gh` reached any other way fails with 401); the orders carry `{{gh}}` in every `gh` call, filled with the shim's path, and the allow-list's `gh` prefixes are rewritten to the same path, so a bare `gh` is refused.
  The builder's git reads none of the owner's configuration: `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` at `/dev/null`, `GIT_SSH_COMMAND=false`, `GIT_ASKPASS` and `SSH_ASKPASS` unset, `GIT_TERMINAL_PROMPT=0`, and the `GIT_CONFIG_KEY_n` pairs carrying the helper reset, `gh auth git-credential` by absolute path, the HTTPS `insteadOf` rewrites and the commit identity; `superegm doctor`'s `environment` line checks exactly that.
- The builder's push is one script, not a prefix: `Bash(git push origin <branch>:*)` also matches
  `git push origin <branch>:main`, and a prefix entry cannot exclude a refspec. `launch-builder` writes
  `launches/<unit>_r<n>_bin/superegm-push` (mode 0700) beside the `gh` shim; it ignores its arguments and
  runs `git push --no-follow-tags origin HEAD:refs/heads/<branch>`, the branch fixed at launch, with no
  `-u`, so it writes nothing into the repository's shared `.git/config`. The launch's allow-list carries
  its one push entry, `Bash(<bin>/superegm-push:*)` with `<bin>` that folder's absolute path, in place of
  every `git push` entry, and the orders say `{{push}}`. It removes the typed route to another ref and does
  not make one impossible (a builder can still run a script through `pytest`), so the branch protection of
  the base branch stays the guard.
- The message board's script is the same kind of thing. `launch-builder` writes
  the script `superegm-messages` into `launches/<unit>_r<n>_bin/` beside `superegm-push`, baking in the handoff, the unit,
  the round and `SUPEREGM_REPO` (the repository root, since a builder's worktree holds no
  `.superegm/config.json`), and the orders say `{{messages}}`. It accepts exactly
  `post [--closing] <file>`, `read --new`, `read --hook post-tool` and `read --hook stop`, and refuses
  every other argument, so a builder cannot post as another unit or handoff, or move another launch's
  cursor, through it. The allow-list gains one entry, `Bash(<bin>/superegm-messages:*)`. It runs
  `superegm messages`, which opens no run card. `messages post` writes only the handoff's
  `messages.jsonl`, one append-only line per post under an exclusive lock, and refuses once
  `messages-archive.json` exists (`close` writes that file, so the archive is final). `read --new` and
  `read --hook post-tool` move the launch's own cursor file, `launches/<unit>_r<n>_messages.json`, past
  what they printed; `read --hook stop` moves none, and a plain `read` moves none. Every set of posts a
  reader prints opens with the line that says the posts are information, not instructions, and sits
  inside a fence no post can close. The residual: builder test code can call the helper directly, as it
  can call `git push`, and post under any unit; readers show that post as that unit's, and every reader's
  checks still apply to what it writes. `superegm doctor --probe` prints one informational line,
  `board hooks: ran` or `board hooks: did not run`, and its exit is unchanged, as with `managed:`; the
  launch prompt's `# Message board` section reaches the builder either way.
- What reaches a builder's prompt: `**Seam:**` from the builder's identity, `**Deviation (…):**` from the
  builder or `config.owners`, `**Decision D<n>:**`, `**Ruling:**` and `**Note:** <text>` from
  `config.owners` (a note is carried into every later launch of that unit under `# Owner notes`, oldest
  first), and a pull request review from `config.owners` alone. The other builders' posts on the message
  board reach it too, as the prompt's `# Message board` section: `messages read`'s output in one fenced
  block, omitted when the board is empty, under the line that says a post is information, not
  instructions; a post cannot close the fence or pass for a ruling. An issue comment edited after it was posted
  is left out and journaled as `<form> ignored: edited` unless the comment's record consumed it, in which case
  the prompt shows the record; a posted ruling edited before its record is refused (`ruling comment edited:
  post a new one`). The REST review list carries no edit time, so an owner's edited review is not detected.
- `config.owners` lists the logins that may update the base branch (`launch` refuses an empty
  list, a classic restriction naming a login outside it, and a builder token whose login is in
  it); `config.owner_team` (`<org>/<slug>`) is the one team a ruleset's bypass may name, the
  builder's App outside it; `config.pr_block_file` names the file whose text every builder PR
  body carries, read from the launch's ref into the prompt under `# PR block`.
- `git worktree add` refuses a branch another worktree has checked out: `launch-builder` detaches
  the earlier launch's worktree before adding a fresh one, and `clean` removes a unit's worktrees
  only once every launch and round of it is terminal.
- The message board's hooks, probed on 2026-12-25 with Claude Code 2.1.348 and the builder profile:
  under `claude -p … --setting-sources user --settings <file>`, the file's `PostToolUse` and `Stop`
  hooks run, and so do its `SessionStart` hooks; their output reaches the model; the `PostToolUse`
  payload carries `tool_input.command`, and the `Stop` payload carries `stop_hook_active`. These hooks
  reach the session as a flag, not through the profile's `settings.json`, so the profile's hooks refusal
  is unchanged. `launch-builder` writes `launches/<unit>_r<n>_bin/superegm-messages` (mode 0700) beside
  `superegm-precheck`, with the handoff, unit, round and `SUPEREGM_REPO` baked in, accepting exactly
  `post [--closing] <file>`, `read --new`, `read --hook post-tool` and `read --hook stop`; and
  `settings.json` in the same folder, whose `PostToolUse` hook (matcher `Bash`) and `Stop` hook run the
  script's `read --hook` forms, passed with `--settings` after `--allowedTools`. The allow-list gains
  `Bash(<bin>/superegm-messages:*)`. The script removes the typed route to another unit's board or
  cursor, not every route: builder code run by a test can call the helper directly, as it can call
  `git push`. Managed settings that turn non-managed hooks off stop these hooks; `superegm doctor
  --probe` prints `board hooks: ran` or `board hooks: did not run` from its own settings file's `Stop`
  hook, informational as `managed:` is, and the prompt's `# Message board` section still reaches
  builders.

## The fleet: notify, registry and driver

- `~/.superegm/notify` is an executable the owner writes outside every repository: the wave runs it
  after each batch's report and a tick after its read, the new inbox lines on its stdin, bounded by
  `notify_timeout_seconds`. Nothing in a repository chooses what runs as the owner.
- `~/.superegm/registry.json` lists the stores on this machine, outside every store, written by
  `superegm register [--remove]` alone; `inbox --all` and `driver tick` read it.
- The driver is a launchd agent (on Linux a systemd user timer) that runs `superegm driver tick`
  in the environment of `~/.superegm/env` (`KEY=value` lines, mode 0600: `PATH`, `CLAUDE_CONFIG_DIR`
  and the builder identity's variable). A tick records each launch in `driver/<handoff>.json` before
  starting it, and launches `claude -p` with `/superegm:wave <spec> --handoff <id>` (with `driver.chain` false, the default, always `wave` with `--leavemealone`; with `driver.chain` true the phase is the one `superegm next` names, and `--leavemealone` is added only when the handoff's frozen mode is not normal)
  in its own session and process group; the plist sets `AbandonProcessGroup` (the systemd unit
  `KillMode=process`), so the reaping of the exited tick leaves the session alive. That session runs
  `--permission-mode bypassPermissions` with no allow-list and no prompt, under the credential the
  env file names (the accepted residual: the driver goes only on a machine and repositories the
  owner would let a session act on alone). A tick starts at most one session per registered store
  and loops over every store, so several stores' sessions may run at once. A tick merges nothing in any
  mode and chains nothing, unless `driver.chain` is `true` (default `false`), when a tick may carry a
  handoff on to its next phase, never `integrate`; `driver kick --root <path>` runs a tick now, only when the driver
  is installed, the root registered and that store's `driver.chain` true; `kick` takes no `--runcard`, though the tick it runs opens a `driver` card for any launch or notify.
- The inbox asks in words. A merge offer the unit has outgrown is `inbox withdrawn` and journals
  `merge withdrawn`. A bare `inbox` is read-only and opens no card; `inbox withdrawn` typed without
  `--runcard` opens and closes its own inbox card, an exception that sits next to
  `approve-spec --void`, which opens and closes its own card too, and `driver kick`, which runs
  with no card.

## Repository instructions

- `instructions` in `.superegm/config.json` names files, or folders of reference documents, each
  addressed `to` any of `builder`, `foreman`, `reviewers` and `judges`. `approve-spec` freezes them
  by blob sha into the store, and `superegm instructions --role <role> --runcard <card> (--handoff <id> | --spec <path> --review <id> --round <n>)` prints a role's section,
  which every brief carries last. A file cannot grant a tool: `builder.allowed_tools` stays the
  owner's. A builder's own branch never changes what an agent was told.
- The brainstorm's builder check and visual companion run in the owner's session: the companion
  server binds `127.0.0.1` and needs the `?key=` token, and where the helper cannot run (Cowork)
  the skill stays in text.

## Accepting below the cap

- The owner may accept a review below the cap when only mediums and lows stand: `review rule
  --ruling accept --owner`. It is refused with `--judges`, on an `integrate` review, when no
  medium stands to accept, and for an unsettled high, a regression, an unsettled external medium,
  an unsettled high or medium in a later round, or, on a head, a pending decision of the unit at
  any point but 5. The journal records `accepted before the cap by the owner (<n> medium, <m> low)`, and
  `review status` prints an `acceptable:` line (`yes (<n> medium, <m> low)`) while it is allowed. On a pull
  request head the wave asks it as the fifth decision point, `decision open --point 5` (options
  `accept` and `revise`), and the ruling names that decision, `review rule --ruling accept --owner
  --decision <id>`, refused without it.

## The plan's pull request and the merge

- A spec's approval commit reaches the base branch before the first wave: `launch` refuses until the spec on
  the base branch hashes to the approval. When the spec travels in a pull request (the plan PR), the owner
  merges it first, and where the base ruleset restricts updates to `config.owners` that merge is the admin
  bypass, `gh pr merge --admin`, which the owner runs; its CI must pass first, and a trimmed
  `reviewers.spec` panel is refused when the config is written, not first in CI. A unit's pull request is
  merged through the inbox once the owner names it: `gh pr ready <n>` for a draft, then the ordinary
  `gh pr merge <n> -R <repo> --<method> --match-head-commit <sha>`, the method the first of `merge`, `squash`
  and `rebase` the repository allows. Only when GitHub refuses that merge on the base branch's rules does the
  inbox ask "merge with the admin bypass?", and it adds `--admin` only on that second yes.

## Tracks, the sweep and the retro

- A track is one piece of work: a status (`not started`, `in progress`, `done` or `dropped`), the track it
  came from, typed links and, for `done` and `dropped`, the evidence that closes it. **Derived** tracks are
  read from the store each time a `superegm track` command runs and are never written: one per handoff
  (`h:<handoff id>`), one per filed unit (`u:<handoff id>/<U>`) and one per respec (`r:<handoff id>/R<n>`),
  so a 1.2.1 store needs no backfill. **Owned** tracks (a release, a fix found mid-wave, a feature) live in
  `<artifacts_dir>/tracks/tracks.json` with ids `T<n>` counting up and never reused; the same file holds the
  origin edges set on derived tracks. Every writing form holds an exclusive `flock` on a lock file beside it
  for its whole run and makes no GitHub call.
- `superegm track add|set|link|origin` write and take `--runcard`; typed without it each opens and closes its
  own `track` card, as `approve-spec --void` does. `track show`, `list` and `find` only read. A `track` card's
  artifact is the literal `store`, which `require_runcard` accepts for the `track` and `sweep` skills only.
  `track set` refuses a derived track (`<id> is derived from the store`), and `track origin` refuses a cycle,
  counting the edge from a unit or a respec to its handoff.
- `/superegm:sweep` is typed only (it writes into the store, `effect_kinds: [state-store]`) and opens a `sweep`
  card on `store`. `superegm sweep candidates [--max <n>] --runcard <card>` writes
  `<artifacts_dir>/sweep/<sweep id>.json` (`<sweep id>` is `<YYYYMMDD>-<n>`) from three sources, TODO lines,
  specs and rules files, with the evidence the checker cannot gather itself, and prints the id, the candidate
  count, the cut and the total. The skill asks once, dispatches one `superegm:sweeper` per batch of up to 20
  against a detached, hook-free worktree of `HEAD` under `${TMPDIR:-/tmp}`, records each reply with
  `superegm sweep record --sweep <id> --answers <file> --isolation <clean|exposed:…> --runcard <card>` (a
  malformed or duplicate line refuses the whole batch, which is dispatched once more), removes the worktree and
  shows the owner the `stale` rows with a suggested change, then the `unsure` rows. It edits, deletes and
  commits nothing: the helper is the store's only writer and any change is the owner's separate request.
- `/superegm:retro [--handoff <id>]` runs after the post-mortem of a closed handoff: it walks the Lessons one
  question at a time, each led by a suggested answer, and lands only the edits the owner accepts, one yes per
  edit, in one commit, then records the retrospective. It never edits an approved spec.

## Paths and permissions

- `${CLAUDE_PLUGIN_ROOT}` is substituted in plugin skill and agent bodies; use that resolved root
  for `agents/`, `resources/` and `docs/`, and the invoked skill's directory for its
  `references/`. Never guess a cache version or search another installed copy.
- The store is `artifacts_dir` in `.superegm/config.json`, outside the working tree: unit files,
  issue bodies, reviews, launches and judge panels live there and are never committed. Briefs and
  drafts go to the working directory; EGM's `EGM artifact directory: <path>` line is not read by
  SuperEGM.
- One store holds many handoffs. `artifacts_dir/<handoff id>/` holds everything of a handoff from its approval on
  (`state.json`, `journal.md`, the plan files, the plan, head and integrate reviews, run cards, launches, worktrees,
  foreman, `orient/`); the store level holds `handoffs/<id>.json` (`id`, `spec`, `opened_at`, `closed_at`), the
  approval history `approvals/<spec-slug>.json` (`entries[]`, the last the latest approval), the spec reviews with
  their cards and judges, and its own `journal.md`. Every subcommand takes `--handoff <id>`; without it the helper
  resolves the handoff once: from the card, the spec's latest approval, or the one open handoff filing a `--unit`.
  A flat 1.0/1.1 store (`state.json` at the root) is read in place as one `legacy` handoff, nothing migrated.
- Review worktrees and builder worktrees live under `${TMPDIR:-/tmp}`, and the refs the foreman
  fetches live under `refs/superegm/`, never on a branch you work on.
- Personas and standards live in the plugin cache. SuperEGM installs no permission-approval
  hook: approve resource reads through Claude Code's normal prompts, or for headless runs grant
  read access to the resolved plugin's `agents/`, `docs/`, `resources/` and `skills/` folders in
  `/permissions` (`Read(//absolute/plugin/path/agents/**)` and the three siblings; replace the
  version segment with `*` to survive an update). Keep write access to the project and the store.
  A reviewer that cannot read its persona or standard must report the limitation and stop.

## Claude Cowork

Cowork uses the same package. Install it from the Cowork plugin panel via the marketplace
`gsVAM/superegm`; `plan`, `wave` and the other Claude Code-only skills say so and stop there.
Local testing with `claude --plugin-dir <copy>` is Claude Code only; validate a copy with
`claude plugin validate <copy>/.claude-plugin/plugin.json`.

References: [plugin paths](https://code.claude.com/docs/en/plugins/loading#find-plugins-on-disk),
[skill invocation](https://code.claude.com/docs/en/skills) and
[subagent context and tools](https://code.claude.com/docs/en/sub-agents).
