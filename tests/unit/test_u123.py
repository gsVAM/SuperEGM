# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U123's pins of the behaviour gate (1.3.1 design sections 4.1 to 4.3).

"""U123: in a 1.3.1 body `collect` and `precheck` run the PR body's `### Behaviours` map inside the DoD runs' hold,
each command admitted by `check_command` and run through `run_mapped` on a clone of the merge base (where it must
fail) and in the review worktree (where it must pass), and exempt from the test delta the test files Scope names as
files; a 1.3.0 body is gated as in 1.3. Fixtures: conftest's `world` and test_foreman's `seed`, `pr_repo`,
`dispatched` and `open_head_review`."""

import pytest

from superegm import collect


@pytest.mark.parametrize("command, admissible", [
    ("pytest tests/unit/test_u121.py::test_add_takes_the_next_id -q", True),
    ("python3 -m pytest tests/unit/test_u121.py::test_add_takes_the_next_id -q", True),
    ("pytest tests/a.py::test_x -q && pytest tests/b.py::test_y -q", True),
    ("pytest tests/a.py -k 'x;y' -q", True),
    ("pytest tests/a.py::test_x -q; rm -rf build", False),
    ("pytest tests/a.py::test_x -q & echo done", False),
    ("pytest tests/a.py::test_x -q | tee out.txt", False),
    ("pytest tests/a.py::test_x -q || true", False),
    ("pytest tests/a.py::test_x -q > out.txt", False),
    ("pytest tests/a.py::test_x -q < in.txt", False),
    ("(pytest tests/a.py::test_x -q)", False),
    ("pytest tests/a.py::test_x -q # ; rm -rf build", False),
    ("pytest 'tests/a.py::test_`id`' -q", False),
    ('pytest "tests/a.py::test_$(id)" -q', False),
    ("pytest tests/a.py::test_x -q && rm -rf build", False),
    ("npm test", False),
    ("pytest 'tests/a.py::test_x -q", False),
])
def test_a_map_command_is_admissible_only_from_the_dod_heads_joined_by_and(command, admissible):
    # heads are the first words of the unit's DoD `Run` items' segments; a refusal is a non-empty reason
    reason = collect.check_command(command, {"pytest", "python3"})
    assert (reason is None) is admissible
    assert reason is None or reason.strip()
