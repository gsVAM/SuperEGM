# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U123's pins of the behaviour gate (1.3.1 design sections 4.1 to 4.3).

"""U123: in a 1.3.1 body `collect` and `precheck` run the PR body's `### Behaviours` map inside the DoD runs' hold,
each command admitted by `check_command` and run through `run_mapped` on a clone of the merge base (where it must
fail) and in the review worktree (where it must pass), and exempt from the test delta the test files Scope names as
files; a 1.3.0 body is gated as in 1.3. Fixtures: conftest's `world` and test_foreman's `seed`, `pr_repo`,
`dispatched` and `open_head_review`."""

import os
import time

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


@pytest.fixture
def cwd(tmp_path):
    folder = tmp_path / "empty"
    folder.mkdir()
    return folder


@pytest.fixture
def env():
    return {"PATH": os.environ["PATH"], "GH_TOKEN": "superegm-no-token"}


@pytest.mark.parametrize("command, budget, exit, summary, timed_out, shown", [
    ("printf 'collected 1 item\\n1 passed in 0.1s\\n'", 30, 0, "1 passed in 0.1s", False, "collected 1 item"),
    ("echo boom; exit 3", 30, 3, "boom", False, "boom"),
    ('echo "token=$GH_TOKEN"', 30, 0, "token=superegm-no-token", False, "token=superegm-no-token"),
    ("echo started; sleep 30", 1, None, "started", True, "started"),
    ("echo never", -1, None, None, True, ""),
])
def test_run_mapped_runs_a_command_as_a_dod_item_runs(command, budget, exit, summary, timed_out, shown, cwd, env):
    # `cwd` an empty directory; `env` holds PATH and GH_TOKEN=superegm-no-token alone; a past deadline starts nothing
    run = collect.run_mapped(command, cwd, env, time.time() + budget)
    assert (run["exit"], run["summary"], run["timed_out"]) == (exit, summary, timed_out)
    assert shown in run["out"] and set(run) == {"exit", "summary", "timed_out", "out"}
