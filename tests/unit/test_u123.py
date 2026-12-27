# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U123's pins of the behaviour gate (1.3.1 design sections 4.1 to 4.3).

"""U123: in a 1.3.1 body `collect` and `precheck` run the PR body's `### Behaviours` map inside the DoD runs' hold,
each command admitted by `check_command` and run through `run_mapped` on a clone of the merge base (where it must
fail) and in the review worktree (where it must pass), and exempt from the test delta the test files Scope names as
files; a 1.3.0 body is gated as in 1.3. Fixtures: conftest's `world` and test_foreman's `seed`, `pr_repo`,
`dispatched` and `open_head_review`."""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import superegm as core
import test_foreman
from conftest import set_config
from superegm import collect
from test_foreman import PR, UNIT, prepared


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


@pytest.mark.parametrize("command", ["echo $'\\'' ; touch ran #'", "echo \"${x#'\"'}\" ; touch ran #'"])
def test_a_quote_reading_shlex_and_sh_disagree_on_runs_no_second_command(command, cwd, env):
    # bash, `/bin/sh` on macOS, reads `$'…'` (ANSI-C quoting) and a `'…'` nested in `"${…#…}"` where `shlex` reads one
    # quoted word, so in each the raw text holds a `;` only bash sees; the command runs as the tokens the check saw,
    # each re-quoted, so no second command runs
    assert collect.check_command(command, {"echo"}) is None
    run = collect.run_mapped(collect.admitted_command(command), cwd, env, time.time() + 30)
    assert run["exit"] == 0 and not (cwd / "ran").exists()


@pytest.mark.parametrize("command, heads, printed", [
    ("printf '[%s]' ';' '&&' 'a b' x", {"printf"}, "[;][&&][a b][x]"),
    ("printf '[%s]' x && printf '[%s]' \\;", {"printf"}, "[x][;]"),
])
def test_a_quoted_punctuation_argument_stays_one_argument(command, heads, printed, cwd, env):
    # a quoted or escaped `;` or `&&` is an argument, never an operator: admitted, and run as one argument
    assert collect.check_command(command, heads) is None
    assert collect.check_command("python3 tests/test_parser.py ';'", {"python3"}) is None
    assert collect.run_mapped(collect.admitted_command(command), cwd, env, time.time() + 30)["out"] == printed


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


# The gate's world: test_foreman's PR repository and round, with U01's issue body a 1.3.1 body (its Behaviours and
# DoD `Run` items given), U01's Scope given, and the base and head files below; `mod.new` is what the head adds.
ITEM_1_131 = "Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)"
NEW_DOD = "pytest tests/unit/test_new.py -q"
BASE_FILES = {
    "conftest.py": "",  # the root on `sys.path`, so a test imports `mod`
    "mod.py": "def count():\n    return 2\n",
    "tests/unit/test_old.py": "from mod import count\n\n\ndef test_kept():\n    assert count() == 2\n",
}
HEAD_FILES = {
    "mod.py": BASE_FILES["mod.py"] + "\n\ndef new():\n    return 2\n",
    "tests/unit/test_new.py": "from mod import new\n\n\ndef test_two():\n    assert new() == 2\n\n\n"
                              "def test_none():\n    assert new() is not None\n",
}
SCOPE = (("mod.py", "modify"), ("tests/unit/test_new.py", "create"), ("tests/unit/test_old.py", "modify"),
         ("tests/unit/test_dod.py", "create"))


def body_131(behaviours, dod):
    """U01's issue body in the 1.3.1 form: item 1 the foreman's, the DoD `Run` items `dod`, and `behaviours`."""
    items = "".join(f"{i}. Run `{cmd}` — passes\n" for i, cmd in enumerate(dod, 2))
    return (f"# U01 — Hooks\n\n## Definition of done\n1. {ITEM_1_131}\n{items}{len(dod) + 2}. CI green on the head\n\n"
            "## Behaviours\n" + "".join(f"- {b}: case {b} — holds (§4.2)\n" for b in behaviours) + "\n## Decide before build\n- none\n")


def pr_body_of(dod, map_text=None):
    """The builder's PR body: each DoD `Run` item pasted, then the `### Behaviours` map when given."""
    text = "U01\n\n" + "".join(f"### DoD {i}\n```\n$ {cmd}\nok\n```\n\n" for i, cmd in enumerate(dod, 2))
    if map_text is not None:
        text += f"### Behaviours\n```\n{map_text}\n```\n\n"
    return text + "Closes #2\n"


def section_with(scope):
    cells = ", ".join(f"`{path}` ({how})" for path, how in scope)
    return re.sub(r"^\| Scope paths \| .* \|$", lambda _: f"| Scope paths | {cells} |", test_foreman.SECTION, flags=re.M)


def on_path(tmp_path, monkeypatch):
    """`python3` and `pytest` first on PATH, both this interpreter's, so a run reaches the pytest under test."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, line in (("python3", f"exec '{sys.executable}' \"$@\""), ("pytest", f"exec '{sys.executable}' -m pytest \"$@\"")):
        (bin_dir / name).write_text(f"#!/bin/sh\n{line}\n", encoding="utf-8")
        (bin_dir / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


def gate_world(world, tmp_path, monkeypatch, map_text, *, behaviours=("B1", "B2"), dod=(NEW_DOD,), head=None,
               base=None, scope=SCOPE, max_steps=16, body=None, pr_body=None, before=None, **kw):
    """The round prepared on U01's head (test_foreman's `prepared`), the PR body mapping `map_text`; `before`, when
    given, runs once the body, Scope and config are in place and before the round is prepared."""
    on_path(tmp_path, monkeypatch)
    monkeypatch.setattr(test_foreman, "BODY", body if body is not None else body_131(behaviours, dod))
    monkeypatch.setattr(test_foreman, "SECTION", section_with(scope))
    units = {**core.DEFAULT_CONFIG["units"], "max_steps": max_steps}
    monkeypatch.setattr(test_foreman, "set_config", lambda w, **c: set_config(w, **c, units=units))
    if before is not None:
        before()
    head_files = {k: v for k, v in {**HEAD_FILES, **(head or {})}.items()}
    return prepared(world, tmp_path, monkeypatch, commits=[("feat: the unit", head_files)],
                    base_files={**BASE_FILES, **(base or {})},
                    pr_body=pr_body if pr_body is not None else pr_body_of(dod, map_text), **kw)


def collected(world, w, r=1):
    """`superegm collect` on the prepared round: `(location, claim)` per line of `r<r>/foreman.findings`."""
    code, out = world.run("collect", "--unit", UNIT, "--dispatch", w.did, "--runcard", w.child)
    assert code == 0, out
    lines = (w.dir / f"r{r}/foreman.findings").read_text(encoding="utf-8").splitlines()
    return [tuple(line.split(" | ", 4)[i] for i in (2, 4)) for line in lines], lines


def gate(world, tmp_path, monkeypatch, map_text, **kw):
    w = gate_world(world, tmp_path, monkeypatch, map_text, **kw)
    found, lines = collected(world, w)
    behaviour = [(location, claim) for location, claim in found if claim.startswith("behaviour:")]
    return SimpleNamespace(w=w, found=found, lines=lines, behaviour=behaviour, round_dir=w.dir / "r1",
                           worktree=w.dir / "worktree")


OK1, OK2 = "pytest tests/unit/test_new.py::test_two -q", "pytest tests/unit/test_new.py::test_none -q"


@pytest.mark.parametrize("behaviours_map, max_steps, expected", [
    (f"B1: {OK1}", 16, ["B2 | behaviour: B2 has no test"]),
    (f"B1: {OK1}\nB2: {OK2}\nB3: {OK1}", 16, ["B3 | behaviour: B3 is not a behaviour of U01"]),
    (f"B1: {OK1} && touch ran\nB2: {OK2}", 16, [f"B1 | behaviour: B1 command refused (…): {OK1} && touch ran"]),
    (f"B1: {OK1}\nB1: {OK1}\nB1: {OK1}\nB2: {OK2}", 1, [f"B2 | behaviour: B2 command refused (…): {OK2}"]),
    (f"B1: {OK1} | tee @acme\nB2: {OK2}", 16, [f"B1 | behaviour: B1 command refused (…): {OK1} ¦ tee @ acme"]),
])
def test_every_behaviour_is_mapped_once_admitted_and_masked(world, tmp_path, monkeypatch, behaviours_map, max_steps, expected):
    # U01's 1.3.1 body holds B1 and B2 and the DoD item `Run `pytest tests/unit/test_new.py -q``, `units.max_steps` is
    # `max_steps` (the map holds at most three times it); the head adds tests/unit/test_new.py, whose test_two and
    # test_none fail on the merge base and pass on the head; the PR body's `### Behaviours` fence holds `behaviours_map`;
    # `located` is `<location> | <claim>` of each `behaviour:` line of `r<n>/foreman.findings` after `superegm collect`
    g = gate(world, tmp_path, monkeypatch, behaviours_map, max_steps=max_steps)
    located = [f"{location} | {claim}" for location, claim in g.behaviour]
    review_worktree = g.worktree
    assert [re.sub(r"command refused \(.*\): ", "command refused (…): ", line) for line in located] == expected
    assert not (review_worktree / "ran").exists()  # a refused command is not run


def test_collect_runs_a_map_command_as_the_tokens_the_check_saw(world, tmp_path, monkeypatch):
    # B1 maps `pytest "${x#'"'}" ; touch ran #'`, whose `;` only bash sees: admitted as `pytest` with one argument,
    # it runs as that, on the base and on the head, and `touch ran` runs in neither
    g = gate(world, tmp_path, monkeypatch, "B1: pytest \"${x#'\"'}\" ; touch ran #'", behaviours=("B1",))
    assert [claim.split(" (")[0] for _, claim in g.behaviour] == ["behaviour: B1 fails on the head"]
    assert not (g.worktree / "ran").exists()


OLD_DOD = "python3 -m pytest tests/unit/test_old.py -q"
HEAD_4 = {
    "tests/unit/test_new.py": "from mod import new\n\n\ndef test_two():\n    assert new() == 2\n\n\n"
                              "def test_broken():\n    assert new() == 3\n\n\n"
                              "def test_skips():\n    import pytest\n    pytest.skip('not yet')\n",
    "tests/unit/test_old.py": BASE_FILES["tests/unit/test_old.py"] + "\n\ndef test_added():\n    assert count() == 2\n",
    "src/other.py": "x = 1\n",
}


@pytest.mark.parametrize("command, expected", [
    ("pytest tests/unit/test_new.py::test_two -q", []),
    ("pytest tests/unit/test_old.py::test_kept -q", ["behaviour: B1 passes on the base (pytest tests/unit/test_old.py::test_kept -q)"]),
    ("pytest tests/unit/test_old.py::test_added -q", ["behaviour: B1 passes on the base (pytest tests/unit/test_old.py::test_added -q)"]),
    ("pytest tests/unit/test_new.py::test_broken -q", ["behaviour: B1 fails on the head (pytest tests/unit/test_new.py::test_broken -q)"]),
    ("pytest tests/unit/test_new.py::test_skips -q", ["behaviour: B1 ran no passing test (pytest tests/unit/test_new.py::test_skips -q)"]),
    ("python3 -m pytest tests/unit/test_new.py::test_skips -q",
     ["behaviour: B1 ran no passing test (python3 -m pytest tests/unit/test_new.py::test_skips -q)"]),
    ("python3 -c 'from mod import new'", []),
    ("pytest tests/unit/test_old.py::test_kept -q\nB1: pytest tests/unit/test_old.py::test_added -q",
     ["behaviour: B1 passes on the base (pytest tests/unit/test_old.py::test_kept -q)",
      "behaviour: B1 passes on the base (pytest tests/unit/test_old.py::test_added -q)"]),
])
def test_each_mapped_command_fails_on_the_base_and_passes_on_the_head(world, tmp_path, monkeypatch, command, expected):
    # U01's 1.3.1 body holds B1 alone and the DoD items `Run `pytest tests/unit/test_new.py -q`` and
    # `Run `python3 -m pytest tests/unit/test_old.py -q``; the head adds `mod.new`, adds tests/unit/test_new.py (test_two
    # passes on the head, test_broken fails there, test_skips imports `mod.new` then skips) and adds test_added, which
    # passes without `mod.new`, to tests/unit/test_old.py, whose test_kept the base already holds and passes; the head
    # also changes src/other.py outside Scope; the PR body maps `B1: <command>` (a `\n` in it starts a second B1 line)
    g = gate(world, tmp_path, monkeypatch, f"B1: {command}", behaviours=("B1",), dod=(NEW_DOD, OLD_DOD), head=HEAD_4)
    claims = [claim for _, claim in g.behaviour]
    locations = [location for location, _ in g.behaviour]
    round_dir, lines = g.round_dir, g.lines
    scope_line = next(line for line in lines if line.endswith("| changed path outside Scope paths"))
    behaviour_lines = [line for line in lines if " | behaviour: " in line]
    assert claims == expected  # the `behaviour:` claims of `r<n>/foreman.findings`
    assert all((round_dir / location).is_file() for location in locations)  # each run's whole output, beside `dod/`
    assert len(set(locations)) == len(locations)  # one output file per run, so two B1 lines never share one
    assert all(lines.index(scope_line) < lines.index(line) for line in behaviour_lines)  # after scope and tdd-order


C = "pytest tests/unit/test_new.py::{} -q".format
HEAD_5 = {
    "tests/unit/test_new.py": (
        "import os\nimport subprocess\nimport time\n\n\n"
        "def test_forges():\n    from mod import new\n"
        "    subprocess.run(['git', 'config', 'credential.helper', 'evil'], check=True)\n    assert new() == 2\n\n\n"
        "def test_env():\n    from mod import new\n"
        "    assert (os.environ.get('GH_TOKEN'), os.environ.get('PIP_REQUIRE_VIRTUALENV')) == ('superegm-no-token', '1')\n\n\n"
        "def test_kept():\n    from mod import count\n    assert count() == 2\n\n\n"
        "def test_slow():\n    from mod import new\n    time.sleep(30)\n\n\n"
        "def test_slow_base():\n    try:\n        from mod import new\n    except ImportError:\n        time.sleep(30)\n        raise\n"),
}
DOD_TEST = "pytest tests/unit/test_dod.py -q"


def git_out(*args, cwd):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True).stdout.strip()


@pytest.mark.parametrize("test, dod_sleeps, expected", [
    ("test_forges", False, []),
    ("test_env", False, []),
    ("test_kept", False, [f"<output> | behaviour: B1 passes on the base ({C('test_kept')})"]),
    ("test_slow", False, [f"<output> | behaviour: B1 timed out on the head ({C('test_slow')})"]),
    ("test_slow_base", False, [f"<output> | behaviour: B1 timed out on the base ({C('test_slow_base')})",
                               f"B1 | behaviour: B1 timed out on the head ({C('test_slow_base')})"]),
    ("test_forges", True, [f"B1 | behaviour: B1 timed out on the base ({C('test_forges')})",
                           f"B1 | behaviour: B1 timed out on the head ({C('test_forges')})"]),
])
def test_the_behaviour_runs_stay_in_the_hold_and_leave_nothing_behind(world, tmp_path, monkeypatch, test, dod_sleeps, expected):
    # B1 maps `C(test)`; the DoD item is `Run `pytest tests/unit/test_dod.py -q``, whose one test sleeps 30 s when
    # `dod_sleeps`; test_forges, test_env, test_slow and test_slow_base import `mod.new`, so fail on the base
    # (test_slow_base sleeps 30 s there first); test_forges sets `credential.helper evil` in the checkout's git config
    # and passes on the head; test_env passes on the head when GH_TOKEN is superegm-no-token and
    # PIP_REQUIRE_VIRTUALENV is 1 (`run_env`); test_kept passes on the base; test_slow sleeps 30 s on the head;
    # `foreman.run_timeout_minutes` 0.1, collect's one deadline; `found` is `(location, claim)` per `behaviour:` line;
    # a cut run is located at its output file (`<output>`), a run the deadline left unstarted at `B1`
    dod_file = "import time\n\n\ndef test_dod():\n    " + ("time.sleep(30)\n" if dod_sleeps else "pass\n")
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(tempfile, "tempdir", str(temp))  # every temporary directory collect makes, and only those
    w = gate_world(world, tmp_path, monkeypatch, f"B1: {C(test)}", behaviours=("B1",), dod=(DOD_TEST,),
                   head={**HEAD_5, "tests/unit/test_dod.py": dod_file}, foreman={"run_timeout_minutes": 0.1})
    worktree_list_before = git_out("worktree", "list", "--porcelain", cwd=world.repo)
    temp_entries_before = sorted(os.listdir(temp))
    found = [(location, claim) for location, claim in collected(world, w)[0] if claim.startswith("behaviour:")]
    worktree_list_after = git_out("worktree", "list", "--porcelain", cwd=world.repo)
    temp_entries_after = sorted(os.listdir(temp))
    credential_helper = git_out("config", "--get", "credential.helper", cwd=w.dir / "worktree")
    assert [f"{'B1' if location == 'B1' else '<output>'} | {claim}" for location, claim in found] == expected
    assert all((w.dir / "r1" / location).is_file() for location, _ in found if location != "B1")
    assert credential_helper == ""  # the shared git config written back, as for the DoD runs
    assert worktree_list_after == worktree_list_before and temp_entries_after == temp_entries_before


HOLDS = "B1: holds on the base — mod.count already returns 2 on main"


def test_holds_on_the_base_goes_straight_to_its_ruling(world, tmp_path, monkeypatch):
    # the map holds `B1: holds on the base — mod.count already returns 2 on main` and B2 mapped to a test that fails on
    # the base and passes on the head; `superegm collect` runs nothing for B1
    g = gate(world, tmp_path, monkeypatch, f"{HOLDS}\nB2: {OK1}")
    located = [f"{location} | {claim}" for location, claim in g.behaviour]
    builder_contested = json.loads((g.w.st.path("reviews", g.w.rid) / "round-1.json").read_text(encoding="utf-8"))["builder_contested"]
    assert located == ["B1 | behaviour: B1 holds on the base (mod.count already returns 2 on main)"]
    assert [entry["reason"] for entry in builder_contested] == ["mod.count already returns 2 on main"]
    assert sorted(p.name for p in (g.round_dir / "behaviour").iterdir()) == ["B2-base.txt", "B2-head.txt"]  # nothing for B1


BRANCH = "superegm/sample-42aff4/U01"
FOREMAN_LINE_RE = re.compile(r"^foreman-\d+-\d+ \| high \| (.+) \| regression: no \| (.+)$")


def builder_worktree(world, tmp_path, monkeypatch, w):
    """The builder's worktree on U01's branch at the prepared head, `refs/superegm/base` at the base as `launch`
    fetches it, the working directory inside it and every temporary directory under `tmp_path`."""
    temp = tmp_path / "temp"
    temp.mkdir(exist_ok=True)
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    w.g("fetch", "-q", "--no-write-fetch-head", "origin", "+refs/heads/main:refs/superegm/base",
        f"+refs/pull/{PR}/head:refs/heads/{BRANCH}", cwd=world.repo)
    worktree = tmp_path / "wt"
    w.g("worktree", "add", "-q", str(worktree), BRANCH, cwd=world.repo)
    monkeypatch.chdir(worktree)
    return worktree


def precheck(world, w, tmp_path, pr_body):
    """`superegm precheck --unit U01 --pr-body <file>`: its exit, its output and `(location, claim)` per counted finding."""
    path = tmp_path / "pr_body.md"
    path.write_text(pr_body, encoding="utf-8")
    code, out = world.run("precheck", "--handoff", w.st.handoff_id, "--unit", UNIT, "--pr-body", path)
    return code, out, [m.groups() for line in out.splitlines() if (m := FOREMAN_LINE_RE.match(line))]


@pytest.mark.parametrize("line, code, printed", [
    ("B1: pytest tests/unit/test_old.py::test_kept -q", 1, "behaviour: B1 passes on the base (pytest tests/unit/test_old.py::test_kept -q)"),
    ("B1: holds on the base — mod.count already returns 2 on main", 0, "B1 holds on the base (mod.count already returns 2 on main)"),
])
def test_precheck_runs_the_behaviour_gate_as_collect_does(world, tmp_path, monkeypatch, line, code, printed):
    # `superegm precheck --unit U01 --pr-body <file>` in the builder's worktree, the PR body mapping `line`, run twice;
    # `first_claims` the claims of the findings the first run counts, `first_locations` their run locations, and
    # `collect_claims` collect's claims on the same head but its `holds on the base` one
    w = gate_world(world, tmp_path, monkeypatch, line, behaviours=("B1",))
    builder_worktree(world, tmp_path, monkeypatch, w)
    pr_body = pr_body_of((NEW_DOD,), line)
    first_exit, first_out, first = precheck(world, w, tmp_path, pr_body)
    first_claims = [claim for _, claim in first]
    first_locations = [location for location, claim in first if claim.startswith("behaviour: ") and location != "B1"]
    assert all(Path(location).is_file() for location in first_locations)  # the run's output, kept for the builder
    precheck(world, w, tmp_path, pr_body)
    first_locations_after_second_precheck = first_locations
    monkeypatch.chdir(world.repo)
    collect_claims = [claim for _, claim in collected(world, w)[0] if " holds on the base (" not in claim]
    assert (first_exit, printed in first_out) == (code, True)
    assert first_claims == collect_claims
    assert not any(Path(location).exists() for location in first_locations_after_second_precheck)


@pytest.mark.parametrize("path", ["behaviour/notes.py", "behaviour/B1-base.txt"])
def test_precheck_rewrites_only_a_behaviour_runs_output_location(world, tmp_path, monkeypatch, path):
    # a 1.3.0 body whose head adds `path`, outside Scope (a repository file shaped like a run output included):
    # precheck prints the scope finding at the repository path, as 1.3 does, never under its kept output directory
    w = gate_world(world, tmp_path, monkeypatch, None, body=body_130(), head={path: "x = 1\n"})
    builder_worktree(world, tmp_path, monkeypatch, w)
    _, _, found = precheck(world, w, tmp_path, pr_body_of((NEW_DOD,)))
    assert (path, "changed path outside Scope paths") in found


KEPT = "pytest tests/unit/test_old.py::test_kept -q"


def ruled_round_2(world, tmp_path, monkeypatch, round_1, ruling, round_2_map, behaviours):
    """Round 1 posted on U01 with foreman-1-1 claiming `round_1`; `ruling` (`owner: <text>`, an issue comment the
    round-2 launch fetched, or `judges:p-1 recorded: <text>`, the foreman file's record) after it; round 2 prepared on
    the head, its PR body mapping `round_2_map`."""
    who, _, text = ruling.partition(": ")
    location = "behaviour/B1-base.txt" if "(pytest " in round_1 else round_1.split()[1]
    kw = dict(rounds=[test_foreman.POSTED_R1], launches=test_foreman.TWO_LAUNCHES)
    if who == "owner":
        kw["comments"] = {2: [test_foreman.c(13, "owner", f"**Ruling:** {text}")]}
    else:
        kw.update(decisions=[{"id": "q1", "point": 1, "source": "review r round 1"}],
                  rulings=[{"decision": "q1", "ruling": text, "by": "judges:p-1", "reason": "r", "posted": "comment 13",
                            "posted_at": "2026-11-02T13:00:00Z"}])

    def round_1_posted():
        st0, card0, _ = test_foreman.seed(world, **kw)
        test_foreman.open_head_review(world, st0, card0, "0" * 40, {
            "change-review": "", "foreman": f"foreman-1-1 | high | {location} | regression: no | {round_1}\n"})
    w = gate_world(world, tmp_path, monkeypatch, round_2_map, behaviours=behaviours, before=round_1_posted, **kw)
    if who == "owner":  # the ruling as round 2's launch fetched it, which precheck reads
        w.st.path("launches", f"{UNIT}_r2_comments.md").write_text(
            f"builder: builder-bot\n### issue #2 comment 13 by owner at 2026-11-02T13:00:00Z\n**Ruling:** {text}\n", encoding="utf-8")
    return w


@pytest.mark.parametrize("round_1, ruling, round_2_map, raised", [
    (f"behaviour: B1 passes on the base ({KEPT})", "owner: foreman-1-1 allowed — kept by design", f"B1: {KEPT}", False),
    (f"behaviour: B1 passes on the base ({KEPT})", "owner: foreman-1-1 finding overruled — kept", f"B1: {KEPT}", False),
    (f"behaviour: B1 passes on the base ({KEPT})", "judges:p-1 recorded: foreman-1-1 finding overruled", f"B1: {KEPT}", False),
    (f"behaviour: B1 passes on the base ({KEPT})", "owner: foreman-1-1 allowed — kept by design", f"B1: {KEPT} -x", True),
    (f"behaviour: B1 passes on the base ({KEPT})", "owner: foreman-1-1 finding upheld", f"B1: {KEPT}", True),
    ("behaviour: B2 has no test", "owner: foreman-1-1 finding overruled — B1's test pins it",
     "B1: pytest tests/unit/test_new.py::test_two -q", False),
    ("behaviour: B1 holds on the base (mod.count returns 2)", "owner: foreman-1-1 finding overruled — plan error",
     "B1: holds on the base — mod.count already returns 2 on main", False),
])
def test_a_ruled_behaviour_finding_carries_by_id_kind_and_command(world, tmp_path, monkeypatch, round_1, ruling, round_2_map, raised):
    # U01's body holds B1, and B2 too in the `has no test` row; test_two fails on the base and passes on the head;
    # round 1 posted foreman-1-1 with claim `round_1`; `ruling` precedes round 2 on the same head, whose PR body maps
    # `round_2_map`; `round_2_claims` are round 2's open foreman findings, `precheck_claims` the claims
    # `superegm precheck --unit U01 --pr-body <file>` prints before round 2 on that head and PR body
    behaviours = ("B1", "B2") if "B2 has no test" in round_1 else ("B1",)
    w = ruled_round_2(world, tmp_path, monkeypatch, round_1, ruling, round_2_map, behaviours)
    builder_worktree(world, tmp_path, monkeypatch, w)
    _, out, _ = precheck(world, w, tmp_path, pr_body_of((NEW_DOD,), round_2_map))
    precheck_claims = [line.split(" | ", 4)[4] for line in out.splitlines() if FOREMAN_LINE_RE.match(line)]
    precheck_claims += [line.split(": ", 1)[1] for line in out.splitlines() if line.startswith("expected ")]
    monkeypatch.chdir(world.repo)
    collected(world, w, r=2)
    rnd = json.loads((w.st.path("reviews", w.rid) / "round-2.json").read_text(encoding="utf-8"))
    round_2_claims = [f["claim"] for f in rnd["reviewers"]["foreman"]["findings"] if f["disposition"] is None]
    assert any(c.startswith("behaviour: ") for c in round_2_claims) is raised
    assert any(c.startswith("behaviour: ") for c in precheck_claims) is raised


@pytest.mark.parametrize("command", ["pytest tests/a.py -q | tee out.txt", "a): tests/a.py"])
def test_a_refused_command_carries_by_its_command_whatever_the_reason(command):
    # spec section 4.2: a ruling carries by behaviour id, kind and the command as written, never by the refusal's reason:
    # the same command refused past the map cap, then for its own text, keeps one key, a reason holding `): ` included
    body, cap_body = body_131(("B1",), (NEW_DOD,)), body_131(("B1",), (NEW_DOD,))
    past_cap = collect.behaviour_lines(cap_body, pr_body_of((NEW_DOD,), f"B1: {OK1}\nB1: {OK1}\nB1: {OK1}\nB1: {command}"),
                                       {"units": {"max_steps": 1}})[0][-1]["finding"]
    own = collect.behaviour_lines(body, pr_body_of((NEW_DOD,), f"B1: {command}"), {"units": {"max_steps": 16}})[0][-1]["finding"]
    assert past_cap[1] != own[1]  # two reasons
    shown = collect.shown_text(command, {})
    assert collect.behaviour_key(past_cap[1]) == collect.behaviour_key(own[1]) == ("B1", "command refused", shown)


def test_an_upheld_holds_on_the_base_finding_goes_back_to_the_builder(world, tmp_path, monkeypatch):
    # round 1 posted foreman-1-1, `behaviour: B1 holds on the base (…)`; the owner upheld it; round 2's PR body keeps the
    # line: the finding is raised again and, upheld, is no longer the builder's contest, in collect (no
    # `builder_contested` entry) and in precheck (counted, exit 1), as a settled `dod-<n>` fid's contest is dropped
    claim = "behaviour: B1 holds on the base (mod.count already returns 2 on main)"
    w = ruled_round_2(world, tmp_path, monkeypatch, claim, "owner: foreman-1-1 finding upheld", HOLDS, ("B1",))
    builder_worktree(world, tmp_path, monkeypatch, w)
    code, _, found = precheck(world, w, tmp_path, pr_body_of((NEW_DOD,), HOLDS))
    monkeypatch.chdir(world.repo)
    collected(world, w, r=2)
    rnd = json.loads((w.st.path("reviews", w.rid) / "round-2.json").read_text(encoding="utf-8"))
    open_claims = [f["claim"] for f in rnd["reviewers"]["foreman"]["findings"] if f["disposition"] is None]
    assert [c for c in open_claims if c.startswith("behaviour: ")] == [claim]  # beside `upheld foreman-1-1: no `fixed` reply`
    assert rnd["builder_contested"] == []
    assert (code, [c for _, c in found if c.startswith("behaviour: ")]) == (1, [claim])


def test_an_unruled_holds_on_the_base_finding_keeps_its_id_and_its_one_contest(world, tmp_path, monkeypatch):
    # round 1 posted foreman-1-1, `behaviour: B1 holds on the base (…)` at B1, contested by the builder's map line; no
    # ruling; round 2's PR body maps the same line: the finding is carried under foreman-1-1, posted once, and round 2's
    # one contest entry names foreman-1-1
    claim = "behaviour: B1 holds on the base (mod.count already returns 2 on main)"
    kw = dict(rounds=[test_foreman.POSTED_R1], launches=test_foreman.TWO_LAUNCHES)

    def round_1_posted():
        st0, card0, _ = test_foreman.seed(world, **kw)
        test_foreman.open_head_review(world, st0, card0, "0" * 40, {
            "change-review": "", "foreman": f"foreman-1-1 | high | B1 | regression: no | {claim}\n"})
        path = st0.path("reviews", test_foreman.head_rid(st0), "round-1.json")
        rnd = json.loads(path.read_text(encoding="utf-8"))
        rnd["builder_contested"] = [{"fid": "foreman-1-1", "reason": "mod.count already returns 2 on main"}]
        core.atomic_write(path, rnd)
    w = gate_world(world, tmp_path, monkeypatch, HOLDS, behaviours=("B1",), before=round_1_posted, **kw)
    collected(world, w, r=2)
    rnd = json.loads((w.st.path("reviews", w.rid) / "round-2.json").read_text(encoding="utf-8"))
    holds = [f for f in rnd["reviewers"]["foreman"]["findings"] if f["claim"] == claim]
    assert [(f["id"], f.get("carried_from")) for f in holds] == [("foreman-1-1", 1)]
    assert rnd["builder_contested"] == [{"fid": "foreman-1-1", "reason": "mod.count already returns 2 on main"}]

ITEM_1_130 = "The test for each Step was committed before its implementation (checked by superegm tdd-order)"
Q = "tests/unit/test_q.py"


def body_130(write_path=None, dod=(NEW_DOD,)):
    """U01's issue body in the 1.3.0 form: Steps and the tdd-order item 1; its one Step's `Write` line names
    `write_path`, else tests/unit/test_new.py."""
    items = "".join(f"{i}. Run `{cmd}` — passes\n" for i, cmd in enumerate(dod, 2))
    return (f"# U01 — Hooks\n\n## Definition of done\n1. {ITEM_1_130}\n{items}{len(dod) + 2}. CI green on the head\n\n"
            f"## Steps\n1. Write the failing test `test_two` in `{write_path or 'tests/unit/test_new.py'}`:\n"
            "   Implement `new()` in `mod.py`.\n\n## Decide before build\n- none\n")


@pytest.mark.parametrize("form, scope_path, write_path, raised", [
    ("1.3.1", "tests/unit/test_q.py", None, False),
    ("1.3.1", "tests/unit", None, True),
    ("1.3.1", None, None, True),
    ("1.3.0", "tests/unit/test_q.py", None, True),
    ("1.3.0", "tests/unit/test_q.py", "tests/unit/test_q.py", False),
])
def test_a_1_3_1_body_exempts_the_test_files_its_scope_names_as_files(world, tmp_path, monkeypatch, form, scope_path, write_path, raised):
    # the head removes `assert 2 == 2` from tests/unit/test_q.py, which the base holds; the unit's Scope adds
    # `scope_path` (modify) when given, and a 1.3.0 body's Step `Write` line names `write_path` when given
    scope = SCOPE + (((scope_path, "modify"),) if scope_path else ())
    g = gate(world, tmp_path, monkeypatch, None, scope=scope, body=body_131(("B1",), (NEW_DOD,)) if form == "1.3.1" else body_130(write_path),
             base={Q: "def test_q():\n    assert 1 == 1\n    assert 2 == 2\n"}, head={Q: "def test_q():\n    assert 1 == 1\n"})
    claims = [claim for _, claim in g.found]
    assert any(c.startswith("test-delta: tests/unit/test_q.py:") for c in claims) is raised


def test_a_1_3_0_body_runs_no_behaviour_gate(world, tmp_path, monkeypatch):
    # a 1.3.0 body (Steps, the tdd-order item 1) whose PR body carries `### Behaviours` mapping
    # `B1: pytest tests/unit/test_old.py::test_kept -q` and `B9: true`; `claims_without_map` the same head's claims
    # with that section removed from the PR body
    g = gate(world, tmp_path, monkeypatch, f"B1: {KEPT}\nB9: true", body=body_130())
    claims = [claim for _, claim in g.found]
    behaviour_output_files = sorted(g.round_dir.glob("behaviour/**/*"))
    # the same round collected again on the same head, the PR body without the section
    path = g.w.st.path("foreman", UNIT)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["rounds"][-1]["phase"] = "prepared"
    core.atomic_write(path, data)
    (g.round_dir / "pr_body.md").write_text(pr_body_of((NEW_DOD,)), encoding="utf-8")
    claims_without_map = [claim for _, claim in collected(world, g.w)[0]]
    assert not any(c.startswith("behaviour:") for c in claims)
    assert claims == claims_without_map
    assert behaviour_output_files == []  # nothing under `r<n>/` but what 1.3 writes
