---
name: using-superegm
license: MIT
effects: none
description: Use when starting any conversation - establishes how to find and use skills, requiring skill invocation before ANY response including clarifying questions
---

<!-- From superpowers 7.0.0 (MIT); modified by SuperEGM (gsVAM), 2026: renamed to using-superegm; superegm names, the typed and auto-invoked lists, the phase rule; the Claude Code reference only; the four rules of design section 5 (U19); the inbox line (U23); the driver in the typed list (U24); the line on the brainstorm's review and build design step (U64); the typed list takes the inbox and the owner's answers move there (U70); the retro in the typed list (U87); the `track find` line (U115, 1.3 design section 4.4); the sweep in the typed list (U117, 1.3 design section 5.1). -->

In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.

<EXTREMELY-IMPORTANT>
If you think there is even a 1% chance a skill might apply to what you are doing, you ABSOLUTELY MUST invoke the skill.

IF A SKILL APPLIES TO YOUR TASK, YOU DO NOT HAVE A CHOICE. YOU MUST USE IT.

This is not negotiable. You cannot rationalize your way out of this.
</EXTREMELY-IMPORTANT>

## The Rule

**Invoke relevant or requested skills BEFORE any response or action** — including clarifying questions, exploring the codebase, or checking files. If it turns out wrong for the situation, you don't have to use it.

**Before entering plan mode:** if you haven't already brainstormed, invoke the brainstorming skill first.

Then announce "Using [skill] to [purpose]" and follow the skill exactly. If it has a checklist, create a todo per item.

After a spec is written, the brainstorming skill designs the SDLC workflow that reviews and builds it, from reviewers to `superegm doctor` and the chain, before `/superegm:review-spec`.

In a repository with `.superegm/config.json`, before starting work on a bug, a TODO, an issue or a plan item, run `superegm track find` on it; if a track for it is `done` or `dropped`, say so and show its evidence (`superegm track show <id>`) before doing anything.

## Skill Priority

When multiple skills apply, process skills come first — they set the approach, then implementation skills (frontend-design, etc.) carry it out. Brainstorming and systematic-debugging are SuperEGM's most common process skills, but the rule holds for any of them.

- "Let's build X" → superegm:brainstorming first, then implementation skills.
- "Fix this bug" → superegm:systematic-debugging first, then domain skills.

## Typed only

These skills run only when your human partner types the command. Never invoke them yourself:

- `/superegm:review-spec`, `/superegm:plan`, `/superegm:review-plan`, `/superegm:file`, `/superegm:wave`, `/superegm:interrupt`, `/superegm:clean`, `/superegm:finishing-a-development-branch`, `/superegm:integrate`, `/superegm:judges`, `/superegm:orient`, `/superegm:driver`, `/superegm:inbox`, `/superegm:retro`, `/superegm:sweep`: every skill with external effects (the store, a session, GitHub, a remote branch, a local deletion).
- `/superegm:review-spec` and `/superegm:review-plan`: the two review gates.
- `/superegm:draft` and `/superegm:drift-report`: the two EGM entry skills.

## May be auto-invoked

- `superegm:brainstorming`, `superegm:writing-skills`: `brainstorming` and `writing-skills` run on the owner's request outside any unit.
- `superegm:test-driven-development`, `superegm:systematic-debugging`, `superegm:verification-before-completion`: Only for a filed unit on its branch or for an owner-requested fix on a branch; never during brainstorm, spec or plan.
- `superegm:using-superegm`: this skill, injected at session start.

## Four rules

The store is the memory; the session is not (design section 5):

1. **A fresh session per phase** (or per review cycle) is the normal way to run a long handoff. Never carry a session across phases for hours; after a plugin install or update the next phase starts in a new session, since adapters and skills load at session start.
2. **Commits land on the current branch.** Every skill that commits (`review-spec`'s fixes, `approve-spec`'s approval commit) works on the checkout's current branch and never switches branches or adds a worktree in the owner's checkout: start on the branch you want the commits on.
3. **Worktrees:** the recommended layout is one worktree per handoff, each handoff's work in its own checkout, so two handoffs never share a current branch.
4. **The owner merges in the inbox, with the admin bypass** where the base ruleset restricts updates to the owners: the inbox runs `gh pr merge --admin` once the owner says yes. `doctor` reports the bypass as information; `wave` and `integrate` point to the inbox where they tell you to merge.

No skill asks the owner to post a comment or to paste a command: the owner answers in `/superegm:inbox`, which posts the comment or runs the command; a comment posted by hand still counts.

## Red Flags

These thoughts mean STOP—you're rationalizing:

| Thought | Reality |
|---------|---------|
| "This is just a simple question" | Questions are tasks. Check for skills. |
| "I need more context first" | Skill check comes BEFORE clarifying questions. |
| "Let me explore the codebase first" | Skills tell you HOW to explore. Check first. |
| "I can check git/files quickly" | Files lack conversation context. Check for skills. |
| "Let me gather information first" | Skills tell you HOW to gather information. |
| "This doesn't need a formal skill" | If a skill exists, use it. |
| "I remember this skill" | Skills evolve. Read current version. |
| "This doesn't count as a task" | Action = task. Check for skills. |
| "The skill is overkill" | Simple things become complex. Use it. |
| "I'll just do this one thing first" | Check BEFORE doing anything. |
| "This feels productive" | Undisciplined action wastes time. Skills prevent this. |
| "I know what that means" | Knowing the concept ≠ using the skill. Invoke it. |

## Platform Adaptation

Claude Code is the only harness: read `references/claude-code-tools.md`.

## User Instructions

User instructions (CLAUDE.md, AGENTS.md, GEMINI.md, etc, direct requests) take precedence over skills, which in turn override default behavior. Only skip skill workflows or instructions when your human partner has explicitly told you to.
