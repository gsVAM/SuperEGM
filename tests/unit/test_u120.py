# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U120's sweeper persona tests (1.3 design section 5.2).
"""U120: the sweeper persona's inputs, answer line, evidence rule, isolation and saw: line."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("needle", [
    "the batch's candidate ids, the sweep file's path and the `HEAD` worktree's path",
    "<candidate id> | stale|still true|unsure | <evidence>",
    "`stale` requires evidence cited from the candidate's evidence or the code",
    "every line's `<evidence>` is non-empty",
    "only its batch, the sweep file and the repository at `HEAD`",
    "saw: none", "hook output", "instruction-file text",
])
def test_sweeper_answers_one_line_per_candidate(needle: str) -> None:
  text = " ".join((ROOT / "agents" / "sweeper.md").read_text(encoding="utf-8").split())
  assert needle in text
