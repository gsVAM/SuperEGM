# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U117's tests, 1.3 design section 5.1: the sweep skill; the round-2 needles on the hook-free worktree, the scratch folder, the isolation value and a failed dispatch (1.3 design sections 5.1 and 5.2); the round-3 needles on the hook-free removal, the one retry rule and the report's counts (1.3 design sections 5.2 and 5.3).

"""U117: the `/superegm:sweep` skill: typed only, the helper calls it drives, and that it changes nothing."""

import re

import pytest
from conftest import ROOT


def text(path):
  return (ROOT / path).read_text(encoding="utf-8")


@pytest.mark.parametrize("needle", [
    "runcard open --skill sweep --artifact store", "sweep candidates", "--max <n>", "sweep record --sweep",
    "--isolation", "superegm:sweeper", "reviewers.model", "reviewers.effort", "up to 20",
    "If the owner declines", "no worktree added", "runcard close", "${TMPDIR:-/tmp}", "git worktree add --detach", "git worktree remove",
    "the worktree's path, the sweep file's path and the batch's candidate ids", "beside the worktree", "answer lines only", "saw:",
    "once more", "drops the lines the refusal names and records the rest again", "until `sweep record` accepts", "names no answer line",
    "delete the TODO", "update the line", "mark the spec abandoned", "unsure", "still true", "unanswered",
    "GIT_CONFIG_KEY_0=core.hooksPath", "GIT_CONFIG_KEY_1=core.fsmonitor",  # the worktree is added hook-free
    "mktemp -d", "never `${TMPDIR:-/tmp}` itself",  # a scratch folder of its own per sweep, named by its resolved path
    "exposed:no saw: line",  # the isolation of a reply with no saw: text, a value `sweep record` accepts
    "a sweeper dispatch that fails",  # dispatched once more, then its batch is left unanswered
    "GIT_CONFIG_VALUE_1=false git worktree remove",  # the worktree is removed hook-free too
    "at most twice", "for any cause, the batch is settled with the reply in hand",  # one retry rule per batch
    "every candidate with no entry in `answers`",  # the unanswered count covers every cause
    "when no `sweep record` ran",  # no report path named for a sweep that recorded nothing
])
def test_sweep_skill_drives_the_helper(needle):
  # the card on store, candidates with the owner's --max, the dispatch count asked once (declined: nothing dispatched, no worktree
  # added, the card closed), the HEAD worktree added, named in each dispatch and removed, record per batch (a refusal that names no
  # answer line ends the sweep: the worktree removed, the card closed, the refusal shown), the report, then the card closed
  assert needle in " ".join(text("skills/sweep/SKILL.md").split())


def test_sweep_skill_changes_nothing():
  # anti-goal 5: the skill prints its suggestions and ends; the helper is the store's only writer
  body = text("skills/sweep/SKILL.md")
  assert not re.search(r"git (commit|rm|push|add)\b|\bgh (issue|pr) (close|edit|comment|create)", body)
  assert "changes nothing" in " ".join(body.split())


def test_sweep_is_typed_only():
  # using-superegm lists /superegm:sweep under "## Typed only", before "## May be auto-invoked"
  typed = text("skills/using-superegm/SKILL.md").split("## Typed only", 1)[1].split("## May be auto-invoked", 1)[0]
  assert "/superegm:sweep" in typed
