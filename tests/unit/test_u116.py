# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U116's tests (1.3 design sections 5.1, 5.3 and 6, `superegm sweep candidates` and `sweep record`).

"""U116 (spec section 5.1, What it looks for; section 5.3, What the owner gets): the store-level `sweep` kind,
`superegm sweep candidates` writing `sweep/<sweep id>.json` from the TODO, spec and rules-file sources read at `HEAD`, and
`superegm sweep record` storing one batch's checked answers and rewriting `sweep/<sweep id>.md`."""

import calendar
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import superegm
from conftest import set_config
from superegm import sweep

TODAY = calendar.timegm((2026, 11, 25, 12, 0, 0))  # 2026-11-25, noon UTC
DAY = 86400


def run(world, *argv):
  """`superegm <argv>` as written: its exit code, stdout and stderr."""
  try:
    code = world.main([str(a) for a in argv])
  except SystemExit as stop:
    code = stop.code
  captured = world.capsys.readouterr()
  return SimpleNamespace(code=code, out=captured.out, err=captured.err)


def git(world, *args, env=None):
  done = subprocess.run(["git", *args], cwd=str(world.repo), capture_output=True, text=True,
                        env={**os.environ, **(env or {})}, check=True)
  return done.stdout


def commit(world, files: dict, age_days: float, message="change"):
  """Write `files` (path: text) and commit them dated `age_days` before TODAY; the commit's full sha."""
  for rel, text in files.items():
    path = world.repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
  stamp = f"@{int(TODAY - age_days * DAY)} +0000"
  git(world, "add", "-A")
  git(world, "commit", "-qm", message, env={"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp})
  return git(world, "rev-parse", "HEAD").strip()


def sweep_world(world, repo="o/r"):
  """The world at TODAY with `config.repo` `repo`, committed long ago, and an open sweep card on the store."""
  world.clock = TODAY
  set_config(world, repo=repo)
  git(world, "remote", "set-url", "origin", f"https://github.com/{repo}.git")
  commit(world, {}, 400, "config")
  return world.open_card("sweep", "store")


def sweep_data(world, result):
  """The `.json` the run's first line names."""
  sid = result.out.splitlines()[0].strip()
  return json.loads((world.artifacts / "sweep" / f"{sid}.json").read_text(encoding="utf-8"))


def fake_issues(world, states: dict):
  """`gh issue view <n> -R <repo> --json state` from `states` (`<repo>#<n>`: state); any other issue fails to read."""
  def issue(args, cwd, token=None):
    if args[1] != "view":
      return 1, "", f"unexpected: {args}"
    key = f"{args[args.index('-R') + 1]}#{args[2]}"
    if key in states:
      return 0, json.dumps({"state": states[key]}), ""
    return 1, "", "GraphQL: Could not resolve to an issue or pull request (HTTP 404)"
  world.gh.extend("issue", issue)


def write_tracks(world, tracks: list):
  path = world.artifacts / "tracks/tracks.json"
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_text(json.dumps({"tracks": tracks, "origins": {}}), encoding="utf-8")


def owned_track(tid, title, status, links):
  return {"id": tid, "title": title, "kind": "fix", "status": status, "origin": None, "links": links,
          "evidence": "owner: x" if status in ("done", "dropped") else None}


def test_sweep_store_kind(world):
  # sweep is a store-level kind whose .json and .md files Store.path and Store.kind_of agree on
  artifacts = world.artifacts
  store = superegm.Store(artifacts)
  assert "sweep" in superegm.Store.LEVEL and sweep.WRITES == frozenset({"sweep"})
  assert store.path("sweep", "20261125-1") == artifacts / "sweep/20261125-1.json"
  assert store.path("sweep", "20261125-1.md") == artifacts / "sweep/20261125-1.md"
  assert store.kind_of(artifacts / "sweep/20261125-1.md") == store.kind_of(artifacts / "sweep/20261125-1.json") == "sweep"


@pytest.mark.parametrize("path, line, age_days, candidate, issues, tracks", [
    ("src/a.py", "# TODO(#12): drop the shim", 3, True, {"#12": "CLOSED"}, [{"id": "T1", "status": "done"}]),
    ("src/a.py", "# FIXME see https://github.com/o/r/issues/12", 3, True, {"#12": "CLOSED"}, [{"id": "T1", "status": "done"}]),
    ("src/a.py", "# TODO see https://github.com/x/lib/issues/12", 3, True, {"x/lib#12": "OPEN"}, []),
    ("src/a.py", "# TODO(#13): gh cannot read it", 3, True, {"#13": "unreadable"}, []),
    ("src/a.py", "# XXX U104 left this", 3, True, {}, [{"id": "T2", "status": "in progress"}]),
    ("src/a.py", "# TODO tidy this", 91, True, {}, []),
    ("src/a.py", "# TODO tidy this", 89, False, None, None),
    ("src/a.py", "# todo tidy this", 200, False, None, None),
    ("src/a.py", "# TODOs tidy this", 200, False, None, None),
    ("src/a.py", "# XXXX tidy this", 200, False, None, None),
    ("pkg/tests/t.py", "# TODO tidy this", 200, True, {}, []),
    ("docs/specs/x.md", "TODO(#12) here", 200, False, None, None),
    ("tests/test_a.py", "# TODO(#12)", 200, False, None, None),
])
def test_todo_candidates(world, path, line, age_days, candidate, issues, tracks):
  # today 2026-11-25, config.repo o/r; #12 reads CLOSED, x/lib#12 OPEN, #13 fails to read; owned T1 links issue:#12 (done), T2 unit:U104 (in progress); run: `superegm sweep candidates --runcard <sweep card on store>`; found: its `todo` candidates; dirty: the same run after an uncommitted line inserted above the TODO and an uncommitted `# TODO new` line
  card = sweep_world(world)
  fake_issues(world, {"o/r#12": "CLOSED", "x/lib#12": "OPEN"})
  write_tracks(world, [owned_track("T1", "drop the shim", "done", ["issue:#12"]),
                       owned_track("T2", "later work", "in progress", ["unit:U104"])])
  commit(world, {path: line + "\n"}, age_days)
  result = run(world, "sweep", "candidates", "--runcard", card)
  found = [c for c in sweep_data(world, result)["candidates"] if c["source"] == "todo"]
  (world.repo / path).write_text("x = 1\n" + line + "\n# TODO new\n", encoding="utf-8")
  again = run(world, "sweep", "candidates", "--runcard", card)
  dirty = [c for c in sweep_data(world, again)["candidates"] if c["source"] == "todo"]
  assert result.code == 0 and bool(found) is candidate
  assert not candidate or (found[0]["file"], found[0]["line"], found[0]["text"].strip()) == (path, 1, line)
  assert not candidate or (found[0]["evidence"]["issues"], found[0]["evidence"]["tracks"]) == (issues, tracks)
  assert [(c["file"], c["line"], c["evidence"]["blame"]) for c in dirty] == [(c["file"], c["line"], c["evidence"]["blame"]) for c in found]


def test_todo_tracks_by_link(world):
  # a TODO naming #12 and U104 lists the tracks linking issue:#12 or unit:U104, never one whose title merely holds the word 12 or U104
  card = sweep_world(world)
  fake_issues(world, {"o/r#12": "CLOSED"})
  write_tracks(world, [owned_track("T1", "drop the shim", "done", ["issue:#12"]),
                       owned_track("T2", "later work", "in progress", ["unit:U104"]),
                       owned_track("T3", "fix 12 more things", "not started", []),
                       owned_track("T4", "U104 notes", "not started", [])])
  commit(world, {"src/a.py": "# TODO(#12) U104 left this\n"}, 3)
  result = run(world, "sweep", "candidates", "--runcard", card)
  found = [c for c in sweep_data(world, result)["candidates"] if c["source"] == "todo"]
  assert [t["id"] for t in found[0]["evidence"]["tracks"]] == ["T1", "T2"]


def test_candidates_survive_bytes(world):
  # a TODO line that is not UTF-8 and a binary file under docs/specs/ are kept, the run exiting 0
  card = sweep_world(world)
  (world.repo / "src").mkdir()
  (world.repo / "src/b.py").write_bytes(b"# TODO caf\xe9 tidy\n")
  (world.repo / "docs/specs").mkdir(parents=True)
  (world.repo / "docs/specs/x.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff\xfe")
  commit(world, {}, 200)
  result = run(world, "sweep", "candidates", "--runcard", card)
  assert result.code == 0, result.err
  found = sweep_data(world, result)["candidates"]
  assert [(c["source"], c["file"]) for c in found if c["file"] in ("src/b.py", "docs/specs/x.png")] == [("spec", "docs/specs/x.png"), ("todo", "src/b.py")]


APPROVALS = {  # the approval history of docs/specs/x.md, as `approvals/x.json` holds it
    "none": None,
    "approved": [("H", None)],
    "latest voided": [("H", "R1")],
    "approved, voided, approved again": [("H", "R1"), ("H2", None)],
}


@pytest.mark.parametrize("approvals, age_days, candidate", [
    ("none", 91, True), ("none", 89, False), ("approved", 400, False),
    ("latest voided", 3, True), ("approved, voided, approved again", 3, False),
])
def test_spec_candidates(world, approvals, age_days, candidate):
  # docs/specs/x.md, handoff H when approved; found: the `spec` candidates of `superegm sweep candidates`; x_sha7: x.md's last commit
  card = sweep_world(world)
  spec = world.repo / "docs/specs/x.md"
  history = APPROVALS[approvals]
  if history:
    (world.artifacts / "handoffs").mkdir(parents=True, exist_ok=True)
    (world.artifacts / "handoffs/H.json").write_text(json.dumps({"id": "H", "spec": str(spec), "opened_at": "2026-01-01T00:00:00Z", "closed_at": None}), encoding="utf-8")
    entries = [{"kind": "opening", "path": str(spec), "handoff_id": hid, "voided_by": voided, "approved_at": "2026-01-01T00:00:00Z"} for hid, voided in history]
    (world.artifacts / "approvals/x.json").write_text(json.dumps({"path": str(spec), "entries": entries}), encoding="utf-8")
  commit(world, {"docs/specs/x.md": "# X\n\nA draft.\n"}, age_days + 10, "draft x")
  x_sha7 = commit(world, {"docs/specs/x.md": "# X\n\nA draft, again.\n"}, age_days, "redraft x")[:7]
  result = run(world, "sweep", "candidates", "--runcard", card)
  found = [c for c in sweep_data(world, result)["candidates"] if c["source"] == "spec"]
  assert bool(found) is candidate
  assert not candidate or (found[0]["file"], found[0]["line"]) == ("docs/specs/x.md", 1)
  assert not candidate or (found[0]["evidence"]["blame"]["commit"] == x_sha7 and 1 <= len(found[0]["evidence"]["log"]) <= 5)
  assert not candidate or ([t["id"] for t in found[0]["evidence"]["tracks"]] == (["h:H"] if approvals == "latest voided" else []))


@pytest.mark.parametrize("path, rules", [
    ("CLAUDE.md", True), ("pkg/sub/CLAUDE.md", True), ("docs/claude.md", True), ("AGENTS.md", True),
    ("x/gemini.md", True), (".claude/agents/a.md", True), ("docs/reference/rules.md", True),
    ("README.md", False), ("docs/notes.md", False),
])
def test_rules_files(world, path, rules):
  # the line "See `src/gone.py`." (src/ tracked, src/gone.py not) is a candidate only in a rules file; docs/reference/rules.md is an `instructions` file
  card = sweep_world(world)
  set_config(world, repo="o/r", instructions=[{"file": "docs/reference/rules.md", "to": ["builder"]}])
  commit(world, {"src/a.py": "a = 1\n", path: "# Notes\n\nSee `src/gone.py`.\n"}, 3)
  result = run(world, "sweep", "candidates", "--runcard", card)
  candidates = sweep_data(world, result)["candidates"]
  assert [c["file"] for c in candidates if c["source"] == "rules"] == ([path] if rules else [])


@pytest.mark.parametrize("entry", [{"file": "./docs/reference/rules.md"}, {"dir": "./docs/reference/"}, {"dir": "docs/reference"}])
def test_rules_instructions_spelling(world, entry):
  # an `instructions` file or dir spelled with `./` or a trailing slash names the same tracked file
  card = sweep_world(world)
  set_config(world, repo="o/r", instructions=[{**entry, "to": ["builder"]}])
  commit(world, {"src/a.py": "a = 1\n", "docs/reference/rules.md": "# Notes\n\nSee `src/gone.py`.\n"}, 3)
  result = run(world, "sweep", "candidates", "--runcard", card)
  assert [c["file"] for c in sweep_data(world, result)["candidates"] if c["source"] == "rules"] == ["docs/reference/rules.md"]


@pytest.mark.parametrize("span, candidate", [
    ("src/gone.py", True), ("src/a.py", False), ("src/a.py:12", False), ("src/gone.py:3-9", True),
    ("tests/test_a.py::test_x", False), ("tests/test_gone.py::test_x", True),
    ("src/gone.py --flag", True), ("python3 src/gone.py", False), ("docs/gone/", True), ("docs/specs", False),
    ("src/<name>.py", False), ("src/*.py", False), ("src/{a,b}.py", False), ("src/a>b", False),
    ("README.md", False), ("gsVAM/superegm", False), ("~/src/gone.py", False), ("/src/gone.py", False),
    ("https://github.com/o/r/blob/main/src/gone.py", False), ("refs/heads/main", False), ("origin/main", False),
    ("src/./a.py", False), ("src/../src/a.py", False), ("src/../src/gone.py", True),
])
def test_rules_span(world, span, candidate):
  # tracked: README.md, src/a.py, tests/test_a.py, docs/specs/x.md; CLAUDE.md holds "See `<span>`."; found: the `rules` candidates
  card = sweep_world(world)
  commit(world, {"README.md": "# R\n", "src/a.py": "a = 1\n", "tests/test_a.py": "def test_x():\n  pass\n",
                 "docs/specs/x.md": "# X\n", "CLAUDE.md": f"# Rules\n\nSee `{span}`.\n"}, 3)
  result = run(world, "sweep", "candidates", "--runcard", card)
  found = [c for c in sweep_data(world, result)["candidates"] if c["source"] == "rules"]
  assert bool(found) is candidate
  assert not candidate or False in found[0]["evidence"]["spans"].values()  # the span names nothing tracked


def test_line_evidence_whole(world):
  # a rules line naming an issue and a unit carries their states and tracks; a TODO line holding a path-shaped span says whether it exists
  card = sweep_world(world)
  fake_issues(world, {"o/r#12": "CLOSED"})
  write_tracks(world, [owned_track("T1", "drop the shim", "done", ["issue:#12"]),
                       owned_track("T2", "later work", "in progress", ["unit:U104"])])
  commit(world, {"src/a.py": "# TODO drop `src/gone.py` and `src/a.py`\n",
                 "CLAUDE.md": "See `src/gone.py` until #12 / U104 is completed.\n"}, 200)
  result = run(world, "sweep", "candidates", "--runcard", card)
  by_source = {c["source"]: c["evidence"] for c in sweep_data(world, result)["candidates"]}
  assert by_source["rules"]["issues"] == {"#12": "CLOSED"} and [t["id"] for t in by_source["rules"]["tracks"]] == ["T1", "T2"]
  assert by_source["todo"]["spans"] == {"src/gone.py": False, "src/a.py": True}


def test_candidates_file_and_order(world):
  # 61 unreferenced TODOs blamed 100 to 160 days ago, today 2026-11-25; first, second: `superegm sweep candidates` with a sweep card, then with --max 5; cands, cands2: their files' candidates; bare: no --runcard; track_card: a track card on store
  card = sweep_world(world)
  lines, shas = [], []
  for k in range(61):  # line k + 1 is blamed on commit k, 160 - k days ago
    lines.append(f"# TODO item {k}")
    shas.append(commit(world, {"src/todos.py": "\n".join(lines) + "\n"}, 160 - k, f"item {k}"))
  oldest_blame_sha7, newest_todo_text = shas[0][:7], lines[-1]
  first = run(world, "sweep", "candidates", "--runcard", card)
  cands = sweep_data(world, first)["candidates"]
  second = run(world, "sweep", "candidates", "--max", 5, "--runcard", card)
  cands2 = sweep_data(world, second)["candidates"]
  bare = run(world, "sweep", "candidates")
  track_card = run(world, "sweep", "candidates", "--runcard", world.open_card("track", "store"))
  tail = "\n".join(first.out.splitlines()[1:])  # the count, the cut and the total; line 1's sweep id holds "61"
  assert first.out.splitlines()[0] == "20261125-1" and "60" in tail and "61" in tail
  assert [c["id"] for c in cands] == [f"c{n}" for n in range(1, 61)] and newest_todo_text not in [c["text"] for c in cands]
  assert [c["evidence"]["blame"]["date"] for c in cands] == sorted(c["evidence"]["blame"]["date"] for c in cands)
  assert all(set(c) == {"id", "source", "file", "line", "text", "evidence"} for c in cands)
  assert cands[0]["evidence"]["blame"]["commit"] == oldest_blame_sha7 and len(cands[0]["evidence"]["log"]) == 5
  assert second.out.splitlines()[0] == "20261125-2" and len(cands2) == 5
  assert bare.code == 1 and bare.err.startswith("superegm: runcard: ") and track_card.err.startswith("superegm: runcard: ")


def record(world, card, text, isolation="clean", sid="20261125-1"):
  """`superegm sweep record` of a batch whose answers file holds `text`."""
  answers = world.repo.parent / "answers.txt"
  answers.write_text(text, encoding="utf-8")
  return run(world, "sweep", "record", "--sweep", sid, "--answers", answers, "--isolation", isolation, "--runcard", card)


@pytest.mark.parametrize("answers, bad", [
    ("c1 | stale | src/gone.py is not tracked\nc2 | still true | src/a.py exists", ()),
    ("c1 | unsure | the issue is open but the line is old\n\n", ()),
    ("c1 | stale | the row `| a | b |` names src/gone.py", ()),
    ("c1 | stale | x\nc9 | stale | y", ("c9 | stale | y",)),
    ("c1 | gone | x", ("c1 | gone | x",)),
    ("c1 | stale", ("c1 | stale",)),
    ("c1 | stale | ", ("c1 | stale |",)),
    ("c1 | stale | x\nc1 | unsure | y", ("c1 | unsure | y",)),
    ("c1 | stale | x\nsaw: none", ("saw: none",)),
    ("c9 | stale | y\nc1 | stale | x\nc2 | gone | z", ("c9 | stale | y", "c2 | gone | z")),
])
def test_record_batches(world, answers, bad):
  # sweep 20261125-1 holds c1-c4; result: `sweep record --sweep 20261125-1 --answers <file holding answers> --isolation clean`; data, report: the .json and .md after; again: `c1 | still true | z` recorded next; exposed: `c3 | unsure | x` with exposed:hooks; dirty: `c4 | unsure | x` with the isolation `dirty`
  card = sweep_world(world)
  folder = world.artifacts / "sweep"
  folder.mkdir(parents=True, exist_ok=True)
  blank = {"blame": {"date": "2026-01-01", "commit": "abcdef1"}, "log": [], "issues": {}, "tracks": [], "spans": {}}
  held = [{"id": f"c{n}", "source": "todo", "file": f"src/f{n}.py", "line": n, "text": f"# TODO {n}", "evidence": blank} for n in range(1, 5)]
  (folder / "20261125-1.json").write_text(json.dumps({"candidates": held, "answers": {}, "batches": []}), encoding="utf-8")
  result = record(world, card, answers)
  data = json.loads((folder / "20261125-1.json").read_text(encoding="utf-8"))
  report = (folder / "20261125-1.md").read_text(encoding="utf-8") if (folder / "20261125-1.md").is_file() else ""
  again = record(world, card, "c1 | still true | z")
  exposed = record(world, card, "c3 | unsure | x", isolation="exposed:hooks")
  dirty = record(world, card, "c4 | unsure | x", isolation="dirty")
  data_after = json.loads((folder / "20261125-1.json").read_text(encoding="utf-8"))
  assert result.code == (1 if bad else 0) and all(b in result.err for b in bad)
  assert not bad or data.get("answers", {}) == {}
  assert bad or (data["answers"]["c1"]["evidence"] == answers.split("\n")[0].split(" | ", 2)[2] and data["batches"] == [{"isolation": "clean"}] and data["answers"]["c1"]["batch"] == 0)
  assert bad or all(s in report for s in ("c1", "c4", "unanswered"))
  assert bad or again.code == 1
  assert exposed.code == 0 and data_after["batches"][-1] == {"isolation": "exposed:hooks"} and dirty.code == 1
  assert data_after["answers"]["c3"]["batch"] == len(data_after["batches"]) - 1


def test_record_blank_batch(world):
  # a batch whose answers file holds only blank lines has no bad line: its isolation is recorded with no answer, and every candidate stays unanswered
  card = sweep_world(world)
  folder = world.artifacts / "sweep"
  folder.mkdir(parents=True, exist_ok=True)
  blank = {"blame": {"date": "2026-01-01", "commit": "abcdef1"}, "log": [], "issues": {}, "tracks": [], "spans": {}}
  held = [{"id": "c1", "source": "todo", "file": "src/f1.py", "line": 1, "text": "# TODO 1", "evidence": blank}]
  (folder / "20261125-1.json").write_text(json.dumps({"candidates": held, "answers": {}, "batches": []}), encoding="utf-8")
  result = record(world, card, "\n\n", isolation="exposed:hooks")
  data = json.loads((folder / "20261125-1.json").read_text(encoding="utf-8"))
  assert result.code == 0, result.err
  assert data["answers"] == {} and data["batches"] == [{"isolation": "exposed:hooks"}]
  assert "unanswered" in (folder / "20261125-1.md").read_text(encoding="utf-8")
