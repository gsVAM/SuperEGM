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
