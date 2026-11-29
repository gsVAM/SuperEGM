# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U113's tests (1.3 design sections 4.1 and 4.3, owned tracks and `superegm track`).

"""U113 (spec section 4.1, What a track is; section 4.3, The track subcommand): owned tracks `T<n>` in the store-level
`tracks/tracks.json`, and `superegm track` that adds, sets, links, re-origins, shows, lists and finds them."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

import superegm
from conftest import HELPER
from superegm import track


def run(world, *argv):
  """`superegm <argv>` as written: its exit code, stdout and stderr."""
  try:
    code = world.main([str(a) for a in argv])
  except SystemExit as stop:
    code = stop.code
  captured = world.capsys.readouterr()
  return SimpleNamespace(code=code, out=captured.out, err=captured.err)


def tracks_of(world):
  """`tracks.json` as stored, None when the file is missing."""
  path = world.artifacts / "tracks/tracks.json"
  return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def by_id(world, tid):
  return next(t for t in tracks_of(world)["tracks"] if t["id"] == tid)


@pytest.mark.parametrize("held", [None, "{", "[]", '{"origins": {}}',
                                  '{"tracks": ["x"]}', '{"tracks": [{"title": "no id"}]}', '{"tracks": [{"id": 5}]}',
                                  '{"tracks": [{"id": "T1", "links": "issue:#1"}]}', '{"tracks": [], "origins": []}',
                                  '{"tracks": [], "origins": {"h:x": 5}}'])
def test_tracks_store_kind_and_load(world, held):
  artifacts = world.artifacts
  store = superegm.Store(artifacts)
  if held is not None:
    (artifacts / "tracks").mkdir(parents=True)
    (artifacts / "tracks/tracks.json").write_text(held, encoding="utf-8")
  sweep_card, wave_card = world.open_card("sweep", "store"), world.open_card("wave", "store")
  assert "tracks" in superegm.Store.LEVEL and store.path("tracks", "tracks") == artifacts / "tracks/tracks.json"
  assert store.kind_of(artifacts / "tracks/tracks.json") == "tracks" and track.WRITES == frozenset({"tracks", "runcards"})
  if held is None:
    assert track.load(store) == {"tracks": [], "origins": {}}
  else:
    with pytest.raises(superegm.HandoffError):
      track.load(store)
  assert superegm.require_runcard(argparse.Namespace(runcard=sweep_card), {"sweep"})["artifact"] == "store"
  with pytest.raises(superegm.HandoffError, match="^runcard: "):
    superegm.require_runcard(argparse.Namespace(runcard=wave_card), {"wave"})


@pytest.mark.parametrize("kind, link, ok", [
    ("release", "spec:docs/specs/2026-11-24-superegm-1.3-design.md", True), ("fix", "issue:#301", True),
    ("feature", "pr:#302", True), ("redesign", "unit:U104", True), ("other", "handoff:2026-11-24-superegm-9ee0c2", True),
    ("other", "commit:3233ebb", True), ("other", "review:spec-2026-11-24-superegm-1.3-design-c1", True),
    ("other", "url:https://example.com/x", True),
    ("wave", "issue:#301", False), ("handoff", "issue:#301", False), ("unit", "issue:#301", False),
    ("respec", "issue:#301", False), ("fix", "issue:301", False), ("fix", "bug:7", False),
])
def test_track_add_numbers_owned_tracks(world, kind, link, ok):
  card = world.open_card("track", "store")
  added = run(world, "track", "add", "--kind", kind, "--title", "t", "--link", link, "--runcard", card)
  t1 = tracks_of(world)["tracks"][0] if ok else None
  linked = run(world, "track", "link", "T1", "pr:#303", "--runcard", card)
  t1_after_link = by_id(world, "T1") if ok else None
  bad = run(world, "track", "link", "T1", "bug:7", "--runcard", card)
  assert added.code == (0 if ok else 1)
  assert ok or not (world.artifacts / "tracks/tracks.json").exists()
  assert not ok or ("T1" in added.out and {k: t1[k] for k in ("id", "kind", "status", "origin", "links", "evidence", "closed_at")}
                    == {"id": "T1", "kind": kind, "status": "not started", "origin": None, "links": [link], "evidence": None, "closed_at": None})
  assert not ok or (linked.code == 0 and t1_after_link["links"] == [link, "pr:#303"] and bad.code == 1)


@pytest.mark.parametrize("status, evidence, code, stored", [
    ("done", None, 1, None), ("dropped", None, 1, None),
    ("done", "fixed in #301", 0, "owner: fixed in #301"), ("dropped", "superseded by T4", 0, "owner: superseded by T4"),
    ("in progress", None, 0, None), ("in progress", "x", 1, None), ("not started", "x", 1, None), ("finished", None, 1, None),
])
def test_track_set_requires_evidence(world, status, evidence, code, stored):
  card = world.open_card("track", "store")
  for _ in range(2):
    assert run(world, "track", "add", "--kind", "fix", "--title", "t", "--runcard", card).code == 0
  assert run(world, "track", "set", "T2", "--status", "done", "--evidence", "y", "--runcard", card).code == 0
  assert run(world, "track", "set", "T2", "--status", "in progress", "--runcard", card).code == 0
  reopened = by_id(world, "T2")
  path = world.artifacts / "tracks/tracks.json"
  tracks_json_before = path.read_text(encoding="utf-8")
  given = ("--evidence", evidence) if evidence else ()
  result = run(world, "track", "set", "T1", "--status", status, *given, "--runcard", card)
  tracks_json_after = path.read_text(encoding="utf-8")
  t1 = by_id(world, "T1")
  assert result.code == code and t1["evidence"] == stored
  assert t1["status"] == (status if code == 0 else "not started") and (code == 0 or tracks_json_after == tracks_json_before)
  assert code or {k: t1["history"][-1][k] for k in ("status", "by")} == {"status": status, "by": "track set"}
  assert code or status in ("in progress", "not started") or t1["closed_at"]
  assert reopened["evidence"] is None and reopened["closed_at"] is None


def origin_in(world, tid):
  """A `T<n>`'s `origin` field, a derived id's `origins` entry, None for neither."""
  data = tracks_of(world)
  if tid.startswith("T"):
    return next((t["origin"] for t in data["tracks"] if t["id"] == tid), None)
  return data["origins"].get(tid)


@pytest.mark.parametrize("before, edge, ok", [
    ([], ("T1", "T2"), True),
    ([], ("T1", "T1"), False),
    ([], ("T1", "T9"), False),
    ([], ("T9", "T1"), False),
    ([("T1", "T2")], ("T2", "T1"), False),
    ([("T1", "T2"), ("T2", "T3")], ("T3", "T1"), False),
    ([("h:H", "T1")], ("T1", "u:H/U1"), False),
    ([("h:H", "T1")], ("T1", "r:H/R1"), False),
    ([("u:H/U1", "T1")], ("T2", "u:H/U1"), True),
    ([("u:H/U1", "T1")], ("T1", "u:H/U1"), False),
    ([("u:H/U1", "T1")], ("h:H", "u:H/U1"), True),
])
def test_track_origin_refuses_a_cycle(world, before, edge, ok):
  # H is a handoff of the store, U1 filed in it and R1 an open respec of it: the derived ids hold once a reader of the store checks them
  (world.artifacts / "handoffs").mkdir()
  (world.artifacts / "handoffs/H.json").write_text(json.dumps({"id": "H", "spec": str(world.spec), "opened_at": "2026-11-03T00:00:00Z", "closed_at": None}), encoding="utf-8")
  (world.artifacts / "H/respec").mkdir(parents=True)
  (world.artifacts / "H/state.json").write_text(json.dumps({"handoff_id": "H", "units": {"U1": {"number": 5}}}), encoding="utf-8")
  (world.artifacts / "H/respec/R1.open.json").write_text(json.dumps({"id": "R1", "unit": None, "review": "plan-U1-c1", "finding": "f1", "at": "2026-11-03T00:00:00Z"}), encoding="utf-8")
  card = world.open_card("track", "store")
  path = world.artifacts / "tracks/tracks.json"
  for _ in range(3):
    assert run(world, "track", "add", "--kind", "fix", "--title", "t", "--runcard", card).code == 0
  for pair in before:
    assert run(world, "track", "origin", *pair, "--runcard", card).code == 0
  tracks_json_before, origin_before = path.read_text(encoding="utf-8"), origin_in(world, edge[0])
  result = run(world, "track", "origin", *edge, "--runcard", card)
  tracks_json_after, origin_after = path.read_text(encoding="utf-8"), origin_in(world, edge[0])
  tracks_json = tracks_of(world)
  added = run(world, "track", "add", "--kind", "fix", "--title", "t", "--origin", "T1", "--runcard", card)
  t4 = by_id(world, "T4")
  before_dangling = path.read_text(encoding="utf-8")
  dangling = run(world, "track", "add", "--kind", "fix", "--title", "t", "--origin", "T9", "--runcard", card)
  after_dangling = path.read_text(encoding="utf-8")
  assert result.code == (0 if ok else 1) and (ok or tracks_json_after == tracks_json_before)
  assert origin_after == (edge[1] if ok else origin_before)
  assert all(k.startswith(("h:", "u:", "r:")) for k in tracks_json["origins"])
  assert added.code == 0 and t4["origin"] == "T1" and dangling.code == 1 and after_dangling == before_dangling


@pytest.mark.parametrize("text, links, title, evidence, hit", [
    ("#301", ["issue:#301"], "fix the cap", None, True),
    ("#301", ["pr:#301"], "fix the cap", None, True),
    ("#301", ["issue:#3010"], "fix the cap", None, False),
    ("U104", ["unit:U104"], "spec findings", None, True),
    ("U104", ["unit:U1040"], "spec findings", None, False),
    ("u104", ["unit:U104"], "spec findings", None, False),
    ("T1", [], "fix the cap", None, True),
    ("cap", [], "fix the cap", None, True),
    ("Cap", [], "fix the cap.", None, True),
    ("ca", [], "fix the cap", None, False),
    ("merged", [], "fix the cap", "owner: merged in #301", True),
    ("the cap", [], "fix the cap", None, True),
    ("fix cap", [], "fix the cap", None, False),
    ("301", ["issue:#301"], "fix the cap", None, False),
])
def test_track_find_matches_whole_tokens(world, text, links, title, evidence, hit):
  t1 = {"id": "T1", "title": title, "links": links, "evidence": evidence, "status": "done"}
  (world.artifacts / "tracks").mkdir(parents=True)
  (world.artifacts / "tracks/tracks.json").write_text(json.dumps({"tracks": [t1], "origins": {}}), encoding="utf-8")
  found = run(world, "track", "find", text).out.splitlines()
  assert track.matches(t1, text) is hit
  assert len(found) == int(hit) and (not hit or found[0].startswith("done"))


def test_track_show_and_list(world):
  card = world.open_card("track", "store")
  for argv in (("add", "--kind", "release", "--title", "1.3 release"), ("set", "T1", "--status", "done", "--evidence", "y"),
               ("set", "T1", "--status", "not started"),
               ("add", "--kind", "fix", "--title", "a fix", "--origin", "T1"), ("set", "T2", "--status", "done", "--evidence", "x"),
               ("add", "--kind", "other", "--title", "a loose end", "--origin", "T2")):
    assert run(world, "track", *argv, "--runcard", card).code == 0
  cards = lambda: {p.name: p.read_text(encoding="utf-8") for p in (world.artifacts / "runcards").glob("*.json")}
  run_cards_before = cards()
  ids = lambda *argv: [row.split("\t")[1] for row in run(world, "track", "list", *argv).out.splitlines()]
  listed = {argv: ids(*argv) for argv in ((), ("--open",), ("--status", "done"), ("--kind", "release"))}
  shown = run(world, "track", "show", "T2")
  run(world, "track", "find", "T2")
  run_cards_after_show_list_find = cards()
  assert listed[()] == ["T1", "T2", "T3"] and listed[("--open",)] == ["T1", "T3"]
  assert listed[("--status", "done")] == ["T2"] and listed[("--kind", "release")] == ["T1"]
  assert shown.code == 0 and all(s in shown.out for s in ("T1", "T3", "not started", "done", "owner: x"))
  assert run_cards_after_show_list_find == run_cards_before


def start(world, *argv):
  """`superegm <argv>` as a process of its own, from the repository, in an environment free of any SUPEREGM_ variable."""
  env = {k: v for k, v in os.environ.items() if not k.startswith("SUPEREGM_")}
  return subprocess.Popen([sys.executable, str(HELPER), *[str(a) for a in argv]], env=env, cwd=str(world.repo),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def track_cards(world):
  """The `track` cards of the store, `{file name: card}`."""
  return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in (world.artifacts / "runcards").glob("track-*.json")}


def test_track_writing_forms_open_their_own_card(world):
  add = ("track", "add", "--kind", "fix", "--title", "t")
  racing = [start(world, *add), start(world, *add)]
  pair = SimpleNamespace(ids=[], cards=[])
  for process in racing:
    out, err = process.communicate(timeout=120)
    assert process.returncode == 0, err
    pair.ids.append(out.strip())
  pair.cards = list(track_cards(world).values())
  # the lock is held by someone else: a write waits for it, and opens no card until it has it
  (world.artifacts / "tracks").mkdir(parents=True, exist_ok=True)
  with open(world.artifacts / "tracks/tracks.lock", "a+") as held:
    fcntl.flock(held, fcntl.LOCK_EX)
    waiting = start(world, *add)
    time.sleep(1)
    blocked, cards_while_blocked = waiting.poll() is None, track_cards(world)
    fcntl.flock(held, fcntl.LOCK_UN)
  assert waiting.communicate(timeout=120)[0].strip() == "T3" and waiting.returncode == 0
  assert blocked and len(cards_while_blocked) == 2 and len(track_cards(world)) == 3
  before = set(track_cards(world))
  typed = run(world, *add)
  [card] = [c for name, c in track_cards(world).items() if name not in before]
  closed_card = world.open_card("track", "store")
  assert run(world, "runcard", "close", closed_card).code == 0
  sweep_card, open_card = world.open_card("sweep", "store"), world.open_card("track", "store")
  given = {name: run(world, *add, "--runcard", cid) for name, cid in
           (("open track", open_card), ("closed track", closed_card), ("open sweep", sweep_card))}
  open_track_card_after = json.loads(next(p for p in (world.artifacts / "runcards").glob(f"{open_card}.json")).read_text(encoding="utf-8"))
  assert typed.code == 0 and (card["skill"], card["artifact"]) == ("track", "store") and card["closed_at"]
  assert sorted(pair.ids) == ["T1", "T2"] and len(pair.cards) == 2 and all(c["closed_at"] for c in pair.cards)
  assert given["open track"].code == 0 and not open_track_card_after["closed_at"]
  assert all(given[c].code == 1 and given[c].err.startswith("superegm: runcard: ") for c in ("closed track", "open sweep"))


def card_of(world, cid):
  return json.loads(next((world.artifacts / "runcards").rglob(f"{cid}.json")).read_text(encoding="utf-8"))


def test_track_card_is_the_literal_store(world):
  """A track card's artifact is the literal `store`: a file of that name in the working directory does not change it,
  and a track card on a spec is no card for a store-wide write (1.3 design section 4.3)."""
  (world.repo / "store").write_text("a file named store\n", encoding="utf-8")
  hid = json.loads((world.artifacts / "approvals/sample.json").read_text(encoding="utf-8"))["handoff_id"]  # the spec's handoff, a row of the store
  (world.artifacts / "handoffs").mkdir()
  (world.artifacts / f"handoffs/{hid}.json").write_text(json.dumps({"id": hid, "spec": str(world.spec), "opened_at": "2026-11-03T00:00:00Z", "closed_at": None}), encoding="utf-8")
  typed = run(world, "track", "add", "--kind", "fix", "--title", "typed")
  track_card = run(world, "runcard", "open", "--skill", "track", "--artifact", "store").out.strip()
  sweep_card = run(world, "runcard", "open", "--skill", "sweep", "--artifact", "store").out.strip()
  spec_card = run(world, "runcard", "open", "--skill", "track", "--artifact", world.spec).out.strip()
  given = run(world, "track", "add", "--kind", "fix", "--title", "given", "--runcard", track_card)
  on_a_spec = run(world, "track", "add", "--kind", "fix", "--title", "on a spec", "--runcard", spec_card)
  assert typed.code == 0, typed.err
  assert [card_of(world, c)["artifact"] for c in (track_card, sweep_card)] == ["store", "store"]
  assert given.code == 0, given.err
  assert on_a_spec.code == 1 and on_a_spec.err.startswith("superegm: runcard: ") and "store" in on_a_spec.err
  assert [t["title"] for t in tracks_of(world)["tracks"]] == ["typed", "given"]
