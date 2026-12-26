# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U125 (1.3.1 design section 6.1)

"""U125 (1.3.1 design section 6.1): `superegm messages post|read`, the handoff's message board. Fixtures: conftest's
`world`, whose plan is replaced by one of units U07 to U09 (the 1.3.0 unit form) and graphed."""

import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import HELPER, UNITS, make_plan, state_of

UNITS_07 = UNITS.replace("U03", "U09").replace("U02", "U08").replace("U01", "U07")


@pytest.fixture
def board(world, tmp_path):
  """The world graphed over units U07 to U09: `(store, handoff id, the handoff's directory)`."""
  import superegm
  plan = make_plan(tmp_path / "plans07", world.repo, UNITS_07)
  code, out = world.run("graph", "--plan", plan)
  assert code == 0, out
  hid = state_of(world)["handoff_id"]
  base = world.artifacts / hid
  assert (base / "state.json").is_file()
  # the handoff's own record, as `approve-spec` opens it (conftest's `approve` writes the approval alone)
  (world.artifacts / "handoffs").mkdir(exist_ok=True)
  (world.artifacts / "handoffs" / f"{hid}.json").write_text(
      json.dumps({"id": hid, "spec": str(world.spec), "opened_at": "2026-12-25T00:00:00Z", "closed_at": None}), encoding="utf-8")
  return superegm.Store(world.artifacts, handoff_id=hid), hid, base


def test_board_store_kinds(board):
  store, _, base = board
  assert store.path("messages") == base / "messages.jsonl" and store.kind_of(base / "messages.jsonl") == "messages"
  assert store.path("messages_archive") == base / "messages-archive.json"
  assert store.kind_of(base / "messages-archive.json") == "messages_archive"
  assert store.path("launches", "U07_r2_messages.json") == base / "launches/U07_r2_messages.json"
  assert store.kind_of(base / "launches/U07_r2_messages.json") == "launches"
  assert store.kind_of(base / "state.json") == "state" and store.kind_of(base / "notes.json") == "file"
  from superegm import messages
  assert messages.WRITES == frozenset({"messages", "launches"})


class Result:
  def __init__(self, code, out):
    self.code, self.out = code, out


@pytest.fixture
def cli(world, board, tmp_path, monkeypatch):
  """`run(*argv, stdin=None)`: `superegm <argv>` in-process from a directory outside the repository with SUPEREGM_REPO
  set to the handoff's checkout, as a builder's launch script runs it; `Result(code, output)`."""
  elsewhere = tmp_path / "elsewhere"
  elsewhere.mkdir()
  monkeypatch.chdir(elsewhere)
  monkeypatch.setenv("SUPEREGM_REPO", str(world.repo))

  def run(*argv, stdin=None):
    if stdin is not None:
      monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    return Result(*world.run(*argv, card=None))
  return run


def write_file(tmp_path, text, name="post.txt"):
  path = tmp_path / name
  path.write_bytes(text.encode("utf-8"))
  return path


def decoded(store):
  path = store.path("messages")
  return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


def test_post_appends_one_post_under_the_lock(world, board, cli, tmp_path):
  store, hid, _ = board
  run_cards = lambda: sorted(p.name for p in world.artifacts.rglob("runcards/*"))
  before = run_cards()
  posted = cli("messages", "post", "--handoff", hid, "--unit", "U07", "--round", "2", "--closing",
               "--file", write_file(tmp_path, "line one\nline two"))
  # two posts started at once, from a directory outside the repository, both land
  env = {**os.environ, "SUPEREGM_REPO": str(world.repo)}
  pair = [subprocess.Popen([sys.executable, str(HELPER), "messages", "post", "--handoff", hid, "--unit", "U08", "--round", "1",
                            "--file", str(write_file(tmp_path, f"parallel {i}", f"p{i}.txt"))],
                           cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for i in range(2)]
  assert [p.wait(timeout=120) for p in pair] == [0, 0], [p.stdout.read() for p in pair]
  lines = decoded(store)
  assert posted.code == 0 and posted.out == ""
  assert set(lines[0]) == {"at", "unit", "round", "closing", "text"}
  assert {k: lines[0][k] for k in ("unit", "round", "closing", "text")} == {"unit": "U07", "round": 2, "closing": True, "text": "line one\nline two"}
  assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d.*", lines[0]["at"])
  assert len(lines) == 3 and [l["unit"] for l in lines[1:]] == ["U08", "U08"]
  assert run_cards() == before
