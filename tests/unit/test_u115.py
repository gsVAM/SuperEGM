# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U115 (1.3 design section 4.4).

"""U115 (1.3 design section 4.4): the inbox keeps a stopped unit's `redesign` row until the unit's track has a child,
its text and the inbox skill naming `track origin <new track> u:<handoff>/<U>`; `using-superegm` and the brainstorming
skill run `superegm track find` first. Fixtures: test_inbox's `seed`, `U`; test_wave's `open_wave_card`."""

import json
import re

import pytest

from conftest import ROOT
from superegm import atomic_write
from superegm.inbox import inbox_items
from test_inbox import U, seed
from test_wave import open_wave_card

STOP = {"by": "judges:p1", "reason": "redesign — why", "at": "t", "brief": "/tmp/b.md"}
KILL = [{"round": 1, "status": "running", "started_at": "t", "result_file": "/w/r1.json", "pid": 4242, "kill_failed": "no exit file"}]


def stopped_world(world):
  """A stopped U01 with a kill-failed launch and a CONFLICTING pull request: its store and handoff id."""
  open_wave_card(world)
  s = seed(world, **U(stopped=STOP, launches=KILL))
  state = json.loads(s.path("state").read_text(encoding="utf-8"))
  state["status"]["units"]["U01"] |= {"status": "conflict", "conflict": True}
  s.path("state").write_text(json.dumps(state), encoding="utf-8")
  return s, s.handoff_id


def rows_of(s, hid):
  return [i for i in inbox_items(s, [s.handoff_id]) if i["subject"] == "U01"]


def skill_text(name):
  return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def test_inbox_skill_describes_the_redesign_row():
  row = next(l for l in skill_text("inbox").splitlines() if l.startswith("- `redesign`"))
  assert "until the unit's track has a child" in row and "superegm track origin <new track> u:<handoff>/<U>" in row


def find_paragraph(name):
  """The paragraph of a skill holding `superegm track find`, whitespace folded."""
  text = skill_text(name)
  return " ".join(next(p for p in re.split(r"\n\s*\n", text) if "superegm track find" in p).split())


def test_using_superegm_checks_tracks_first():
  para = find_paragraph("using-superegm")
  assert all(n in para for n in ("superegm track find", "a bug, a TODO, an issue or a plan item",
                                 "`done` or `dropped`", "evidence", "`.superegm/config.json`", "superegm track show <id>"))


def test_brainstorming_checks_tracks_first():
  para = find_paragraph("brainstorming")
  assert para.startswith("In a repository with `.superegm/config.json`")
  assert all(n in para for n in ("superegm track find", "`done` or `dropped`", "evidence", "`.superegm/config.json`", "superegm track show <id>"))


@pytest.mark.parametrize("tracks, shown", [
  (None, True), ("T1 origin u:H/U01", False), ("T1 origin u:H/U02", True), ("T1 origin h:H", True),
  ("origins {h:H2: u:H/U01}, H2 a second handoff", False), ("tracks.json holding `{`", True),
  ("origins {h:H2: u:H/U01}, no H2 handoff", True), ("T1 origin a list []", True),
])
def test_redesign_row_waits_for_a_child_track(world, tracks, shown):
  s, hid = stopped_world(world)
  baseline = rows_of(s, hid)  # no tracks/ folder
  target = f"u:{hid}/U01"
  path = s.path("tracks", "tracks")
  path.parent.mkdir(parents=True, exist_ok=True)
  if tracks is None:
    path.parent.rmdir()
  elif tracks.startswith("T1 origin"):
    origin = [] if tracks.endswith("[]") else tracks.split()[-1].replace("u:H/", f"u:{hid}/").replace("h:H", f"h:{hid}")
    atomic_write(path, {"tracks": [{"id": "T1", "title": "t", "kind": "k", "status": "open", "origin": origin, "links": []}], "origins": {}})
  elif tracks.startswith("origins"):
    if "a second handoff" in tracks:  # a real derived track `track origin` could re-origin
      atomic_write(s.path("handoffs", "sample-ffffff"), {"id": "sample-ffffff", "spec": "docs/specs/x.md", "opened_at": "t", "closed_at": None})
    atomic_write(path, {"tracks": [], "origins": {"h:sample-ffffff": target}})
  else:
    path.write_text("{", encoding="utf-8")
  code_rows = rows_of(s, hid)
  redesign = [r for r in code_rows if r["kind"] == "redesign"]
  assert bool(redesign) is shown
  assert not shown or ("/superegm:brainstorming /tmp/b.md" in redesign[0]["action"]
                       and f"superegm track origin <new track> {target}" in redesign[0]["action"])
  assert {"kill_failed", "conflict"} <= {r["kind"].split(" ")[0] for r in baseline}
  assert [r for r in code_rows if r["kind"] != "redesign"] == [r for r in baseline if r["kind"] != "redesign"]
