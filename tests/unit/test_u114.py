# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U114's tests (1.3 design sections 4.1 and 4.2, the derived tracks).

"""U114 (spec section 4.1, What a track is; section 4.2, How derived tracks get their status): every handoff, filed
unit and respec of the store is a track `h:<handoff>`, `u:<handoff>/<U>` or `r:<handoff>/R<n>`, read on every `track`
command and never written."""

import json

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
