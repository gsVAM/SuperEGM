# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U114's tests (1.3 design sections 4.1 and 4.2, the derived tracks).

"""U114 (spec section 4.1, What a track is; section 4.2, How derived tracks get their status): every handoff, filed
unit and respec of the store is a track `h:<handoff>`, `u:<handoff>/<U>` or `r:<handoff>/R<n>`, read on every `track`
command and never written."""

import json
from types import SimpleNamespace

import pytest

import superegm
from superegm import track

SPEC = "docs/specs/x-design.md"


def entry(hid, **extra):
  """An approval entry of the spec opening handoff `hid`."""
  return {"kind": "opening", "handoff_id": hid, "sha256": "a" * 64, "commit": "1111111aaa", "review": "rv-0",
          "approved_at": "2026-11-03T00:00:00Z", "voided_by": None, "escalated": [], "amended": []} | extra


class Facts:
  """A store holding handoff H of SPEC, its tracking issue #40, units U1 to U3 planned and nothing filed; each
  method adds one fact, and `write` lays the files out under `root` and returns the store."""

  def __init__(self, root):
    self.root = root
    self.files = {
        "handoffs/H.json": {"id": "H", "spec": SPEC, "opened_at": "2026-11-03T00:00:00Z", "closed_at": None},
        "approvals/x-design.json": {"path": SPEC, "entries": [entry("H")]},
        "H/state.json": {"handoff_id": "H", "tracking": {"number": 40}, "units": {}},
        "H/handoff_units.json": {"units": {u: {"id": u, "title": t} for u, t in
                                           (("U1", "The first unit"), ("U2", "The second unit"), ("U3", "The third unit"))}},
    }

  def units(self):
    return self.files["H/state.json"]["units"]

  def file(self, uid, number, **record):
    self.units()[uid] = {"number": number} | record
    return self

  def merged(self, uid, number, pr, at):
    return self.file(uid, number, pr={"number": pr, "merged_at": at})

  def stopped(self, uid, stop, rulings=()):
    self.files[f"H/foreman/{uid}.json"] = {"dispatch_id": None, "rounds": [], "decisions": [], "rulings": list(rulings),
                                           "stopped": {"at": "2026-11-21T00:00:00Z"} | stop}
    return self

  def closed(self, at):
    self.files["handoffs/H.json"]["closed_at"] = self.files["H/state.json"]["closed_at"] = at
    return self

  def voided(self):
    self.files["approvals/x-design.json"]["entries"][-1]["voided_by"] = "owner"
    return self

  def superseded(self):
    self.files["approvals/x-design.json"]["entries"].append(entry("H2", approved_at="2026-11-25T00:00:00Z"))
    self.files["handoffs/H2.json"] = {"id": "H2", "spec": SPEC, "opened_at": "2026-11-25T00:00:00Z", "closed_at": None}
    return self

  def landed(self, uid, confirmed):
    """`status` saw the unit landed (`status.units.<U>.landed`) and the owner confirmed it (`units.<U>.landed_confirmed`)."""
    self.units()[uid]["landed_confirmed"] = confirmed
    self.files["H/state.json"].setdefault("status", {"units": {}})["units"][uid] = {"pr": None, "head": None, "ci": None, "landed": True}
    return self

  def launched(self, uid):
    self.files[f"H/launches/{uid}.json"] = {"launches": [{"round": 1, "status": "running", "started_at": "2026-11-21T00:00:00Z"}]}
    return self

  def respec(self, rid, unit=None):
    """`respec/R<n>.open.json` as `respec open` (or a deviation's `respec` ruling, naming its unit) writes it."""
    self.files[f"H/respec/{rid}.open.json"] = {"id": rid, "unit": unit, "review": "plan-U1-c1", "finding": "f1", "at": "2026-11-21T00:00:00Z"}
    return self

  def respec_approved(self, rid, commit, review):
    self.files["approvals/x-design.json"]["entries"].append(
        entry("H", kind="respec", respec=rid, commit=commit, review=review, approved_at="2026-11-22T00:00:00Z"))
    self.files[f"H/respec/{rid}.json"] = {"touched": [], "untouched": [], "follow_ups": [], "line_map": [], "merged_review": []}
    return self

  def untracked(self):
    del self.files["H/state.json"]["tracking"]
    return self

  def write(self):
    for rel, data in self.files.items():
      path = self.root / rel
      path.parent.mkdir(parents=True, exist_ok=True)
      path.write_text(json.dumps(data), encoding="utf-8")
    return superegm.Store(self.root)


def tracks_by_id(store):
  return {t["id"]: t for t in track.all_tracks(store)}


HANDOFF_FACTS = {
    "H's latest approval voided_by owner, closed_at 2026-11-20T10:00:00Z": lambda f: f.voided().closed("2026-11-20T10:00:00Z"),
    "H voided_by owner and closed 2026-11-20, then a later approval of its spec opened H2":
        lambda f: f.voided().closed("2026-11-20T10:00:00Z").superseded(),
    "closed_at 2026-11-20T10:00:00Z; U1, U2 merged, U3 stopped":
        lambda f: f.merged("U1", 41, 301, "2026-11-19T09:00:00Z").merged("U2", 42, 302, "2026-11-19T10:00:00Z").file("U3", 43)
                   .stopped("U3", {"by": "gsVAM", "reason": "stop"}).closed("2026-11-20T10:00:00Z"),
    "a later approval of its spec opened H2; no filed unit": lambda f: f.superseded(),
    "a later approval of its spec opened H2; U1 filed": lambda f: f.superseded().file("U1", 41),
    "latest approval voided, no closed_at": lambda f: f.voided(),
    "approved, nothing closed": lambda f: f,
}


@pytest.mark.parametrize("facts, status, evidence", [
    ("H's latest approval voided_by owner, closed_at 2026-11-20T10:00:00Z", "dropped", "approval voided by owner; closed 2026-11-20"),
    ("H voided_by owner and closed 2026-11-20, then a later approval of its spec opened H2", "dropped", "approval voided by owner; closed 2026-11-20"),
    ("closed_at 2026-11-20T10:00:00Z; U1, U2 merged, U3 stopped", "done", "closed 2026-11-20; 2 units landed, 1 not"),
    ("a later approval of its spec opened H2; no filed unit", "dropped", "superseded by H2"),
    ("a later approval of its spec opened H2; U1 filed", "in progress", None),
    ("latest approval voided, no closed_at", "in progress", None),
    ("approved, nothing closed", "in progress", None),
])
def test_handoff_track_status(tmp_path, facts, status, evidence):
  # "latest approval" is H's own last entry; store: a store holding `facts`; h: the h:H entry of track.all_tracks(store)
  store = HANDOFF_FACTS[facts](Facts(tmp_path / "with")).write()
  h = tracks_by_id(store)["h:H"]
  h_without_tracking_number = tracks_by_id(HANDOFF_FACTS[facts](Facts(tmp_path / "without")).untracked().write())["h:H"]
  assert (h["id"], h["kind"], h["status"], h["evidence"], h["origin"]) == ("h:H", "handoff", status, evidence, None)
  assert h["title"] == "docs/specs/x-design.md"
  assert h["links"] == ["handoff:H", "spec:docs/specs/x-design.md", "issue:#40"]  # state.json tracking number 40
  assert h_without_tracking_number["links"] == ["handoff:H", "spec:docs/specs/x-design.md"]


def ruling(text, by, reason):
  """A `rulings[]` entry of `foreman/<U>.json` as `decision rule` records it."""
  return {"decision": "D-1", "ruling": text, "by": by, "reason": reason, "posted": "comment 9", "posted_at": "2026-11-21T00:00:00Z"}


UNIT_FACTS = {
    "units.U1.pr #301 merged_at 2026-11-21T09:00:00Z": lambda f: f.merged("U1", 41, 301, "2026-11-21T09:00:00Z"),
    "pr #301 merged 2026-11-21, then foreman stopped by owner":
        lambda f: f.merged("U1", 41, 301, "2026-11-21T09:00:00Z").stopped("U1", {"by": "gsVAM", "reason": "stop"}, [ruling("stop — late", "gsVAM", "late")]),
    "status.units.U1 landed, landed_confirmed 2026-11-22T08:00:00Z": lambda f: f.file("U1", 41).landed("U1", "2026-11-22T08:00:00Z"),
    "stopped.by gsVAM, the ruling `stop — out of scope`":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "gsVAM", "reason": "stop"}, [ruling("stop — out of scope", "gsVAM", "out of scope")]),
    "stopped.by gsVAM, the ruling `stop — out of scope` recorded with reason null":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "gsVAM", "reason": "stop"}, [ruling("stop — out of scope", "gsVAM", None)]),
    "stopped.by gsVAM, reason `stop the unit`, the ruling `stop the unit  — out of scope` typed with two spaces":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "gsVAM", "reason": "stop the unit"}, [ruling("stop the unit  — out of scope", "gsVAM", "out of scope")]),
    "stopped.by judges:p1, the ruling `stop` with reason null":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "judges:p1", "reason": "stop"}, [ruling("stop", "judges:p1", None)]),
    "stopped.by superegm, reason `relaunch spent`, no ruling":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "superegm", "reason": "relaunch spent"}),
    "an earlier ruling `relaunch — flaky`, then stopped.by gsVAM, reason `closed #12 by gsVAM`, no stop ruling":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "gsVAM", "reason": "closed #12 by gsVAM"}, [ruling("relaunch — flaky", "gsVAM", "flaky")]),
    "stopped.by judges:p1 with stopped.brief /tmp/b.md":
        lambda f: f.file("U1", 41).stopped("U1", {"by": "judges:p1", "reason": "redesign", "brief": "/tmp/b.md"}, [ruling("redesign", "judges:p1", None)]),
    "handoff closed 2026-11-20, U1 not landed": lambda f: f.file("U1", 41).closed("2026-11-20T10:00:00Z"),
    "an entry in launches/U1.json": lambda f: f.file("U1", 41).launched("U1"),
    "filed, never launched": lambda f: f.file("U1", 41),
}


@pytest.mark.parametrize("facts, status, evidence", [
    ("units.U1.pr #301 merged_at 2026-11-21T09:00:00Z", "done", "pr:#301 merged 2026-11-21"),
    ("pr #301 merged 2026-11-21, then foreman stopped by owner", "done", "pr:#301 merged 2026-11-21"),
    ("status.units.U1 landed, landed_confirmed 2026-11-22T08:00:00Z", "done", "landed, confirmed by the owner 2026-11-22"),
    ("stopped.by gsVAM, the ruling `stop — out of scope`", "dropped", "stopped by owner: out of scope"),
    ("stopped.by gsVAM, the ruling `stop — out of scope` recorded with reason null", "dropped", "stopped by owner: no reason given"),
    ("stopped.by gsVAM, reason `stop the unit`, the ruling `stop the unit  — out of scope` typed with two spaces", "dropped", "stopped by owner: out of scope"),
    ("stopped.by judges:p1, the ruling `stop` with reason null", "dropped", "stopped by judges: no reason given"),
    ("stopped.by superegm, reason `relaunch spent`, no ruling", "dropped", "stopped by superegm: relaunch spent"),
    ("an earlier ruling `relaunch — flaky`, then stopped.by gsVAM, reason `closed #12 by gsVAM`, no stop ruling", "dropped", "stopped by owner: closed #12 by gsVAM"),
    ("stopped.by judges:p1 with stopped.brief /tmp/b.md", "dropped", "redesign by judges; brief /tmp/b.md"),
    ("handoff closed 2026-11-20, U1 not landed", "dropped", "handoff closed 2026-11-20 without it"),
    ("an entry in launches/U1.json", "in progress", None),
    ("filed, never launched", "not started", None),
])
def test_unit_track_status(tmp_path, facts, status, evidence):
  # U1 filed as issue #41, U2 unfiled; u: the u:H/U1 entry of track.all_tracks(store holding `facts`); unit_ids: the ids of its unit tracks
  f = UNIT_FACTS[facts](Facts(tmp_path))
  f.units()["U2"] = {}  # planned, in state.json, never filed: no issue number
  tracks = track.all_tracks(f.write())
  u = next(t for t in tracks if t["id"] == "u:H/U1")
  unit_ids = [t["id"] for t in tracks if t["kind"] == "unit"]
  assert (u["id"], u["kind"], u["status"], u["evidence"], u["origin"]) == ("u:H/U1", "unit", status, evidence, "h:H")
  assert u["title"] == "U1: The first unit" and u["links"][:2] == ["unit:U1", "issue:#41"]
  assert ("pr:#301" in u["links"]) is ("#301" in facts) and unit_ids == ["u:H/U1"]


RESPEC_FACTS = {
    "approval entry for R1, commit 3233ebb6f1, review rv-1": lambda f: f.respec("R1").respec_approved("R1", "3233ebb6f1", "rv-1"),
    "R1 open, its unit U3 stopped": lambda f: f.file("U3", 43).respec("R1", unit="U3").stopped("U3", {"by": "gsVAM", "reason": "stop"}),
    "R1 open, a later approval opened H2": lambda f: f.respec("R1").superseded(),
    "R1 open, handoff H closed 2026-11-20": lambda f: f.respec("R1").closed("2026-11-20T10:00:00Z"),
    "R1 open": lambda f: f.respec("R1"),
}


@pytest.mark.parametrize("facts, status, evidence", [
    ("approval entry for R1, commit 3233ebb6f1, review rv-1", "done", "commit:3233ebb approved rv-1"),
    ("R1 open, its unit U3 stopped", "dropped", "withdrawn: U3 stopped"),
    ("R1 open, a later approval opened H2", "dropped", "withdrawn: handoff superseded by H2"),
    ("R1 open, handoff H closed 2026-11-20", "dropped", "handoff closed 2026-11-20 without it"),
    ("R1 open", "in progress", None),
])
def test_respec_track_status(tmp_path, facts, status, evidence):
  # r: the r:H/R1 entry of track.all_tracks(store holding `facts`)
  r = tracks_by_id(RESPEC_FACTS[facts](Facts(tmp_path)).write())["r:H/R1"]
  assert (r["id"], r["kind"], r["status"], r["evidence"], r["origin"]) == ("r:H/R1", "respec", status, evidence, "h:H")
  assert r["title"] == "H: respec R1"


def run(world, *argv):
  """`superegm <argv>` as written: its exit code, stdout and stderr."""
  try:
    code = world.main([str(a) for a in argv])
  except SystemExit as stop:
    code = stop.code
  captured = world.capsys.readouterr()
  return SimpleNamespace(code=code, out=captured.out, err=captured.err)


def test_derived_tracks_join_the_commands(world):
  # in this order: a 1.2.1 store (handoff H, U1 filed, respec R1, no tracks/ folder) read by listed[f] (ids `superegm track list <f>` prints), found (ids of `track find U1`) and shown (`track show u:H/U1`), then the tracks/ check; then `track add` makes owned T1; set_: `track set u:H/U1 --status done --evidence x`; origin[(a, b)]: `track origin a b`, run (u:H/U1, T1), then (h:H, r:H/R1), then (h:H, u:H/U1), then (u:H/U9, T1) for an unfiled U9; dangling: `track add --kind fix --title t --origin u:H/U9`; u1_after, shown_after: u:H/U1 and `track show u:H/U1` after (u:H/U1, T1)
  artifacts = world.artifacts
  store = Facts(artifacts).file("U1", 41).respec("R1").write()
  ids = lambda out: [row.split("\t")[1] for row in out.splitlines()]
  listed = {f: ids(run(world, "track", "list", *f).out) for f in ((), ("--kind", "unit"))}
  found = ids(run(world, "track", "find", "U1").out)
  shown = run(world, "track", "show", "u:H/U1")
  assert {"h:H", "u:H/U1", "r:H/R1"} <= set(listed[()]) and not (artifacts / "tracks").exists()  # the tracks/ check, here: the reads wrote nothing
  card = world.open_card("track", "store")
  assert run(world, "track", "add", "--kind", "fix", "--title", "a fix", "--runcard", card).out.strip() == "T1"
  set_ = run(world, "track", "set", "u:H/U1", "--status", "done", "--evidence", "x", "--runcard", card)
  origin = {}
  origin[("u:H/U1", "T1")] = run(world, "track", "origin", "u:H/U1", "T1", "--runcard", card)
  u1_after = tracks_by_id(store)["u:H/U1"]
  shown_after = run(world, "track", "show", "u:H/U1")
  for a, b in (("h:H", "r:H/R1"), ("h:H", "u:H/U1"), ("u:H/U9", "T1")):
    origin[(a, b)] = run(world, "track", "origin", a, b, "--runcard", card)
  dangling = run(world, "track", "add", "--kind", "fix", "--title", "t", "--origin", "u:H/U9", "--runcard", card)
  assert listed[("--kind", "unit")] == ["u:H/U1"] and "u:H/U1" in found and "h:H" in shown.out
  assert set_.code == 1 and "u:H/U1 is derived from the store" in set_.err
  assert origin[("u:H/U1", "T1")].code == 0 and track.load(store)["origins"]["u:H/U1"] == "T1"
  assert u1_after["origin"] == "T1" and "T1" in shown_after.out  # all_tracks and show report the owner's origin
  assert origin[("h:H", "r:H/R1")].code == 1 and origin[("h:H", "u:H/U1")].code == 0  # u:H/U1's derived edge was replaced
  assert origin[("u:H/U9", "T1")].code == 1 and "u:H/U9" not in track.load(store)["origins"]
  assert dangling.code == 1 and [x["id"] for x in track.load(store)["tracks"]] == ["T1"]
