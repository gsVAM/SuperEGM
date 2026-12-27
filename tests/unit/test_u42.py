# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U42's pins of spec section 6 (the units limits: registered, validated, refused over, the bytes warning gone).
# Modified by SuperEGM (gsVAM), 2026: U122's pin that `units.max_steps` caps a 1.3.1 unit's behaviours, with the `10 Steps` row re-pinned (1.3.1 design section 3.1).

"""U42: `scan` registers and validates the `units` limits, refuses an unfiled unit over one of them,
drops the 24,576-byte warning, and the plan documents state the limits."""

import json

import pytest
import superegm as core
from superegm import scan

from conftest import REPO, ROOT, set_config
from test_plan import FENCE, body_of, file_unit, find, graph, plan_text, planned


def graphed(world, *edits):
  """Plan the sample units (the plan text edited by each `(old, new)` of `edits`) and graph them; the plan file."""
  spec, sha, plan, card = planned(world)
  text = plan_text(spec)
  for old, new in edits:
    assert old in text
    text = text.replace(old, new, 1)
  plan.write_text(text, encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  return plan


def scan_with(world, *edits, plan=None, **units):
  """Scan the graphed sample units with `units.*` set in the repository's config."""
  plan = plan or graphed(world, *edits)
  set_config(world, repo=REPO, units={**core.DEFAULT_CONFIG["units"], **units})
  return world.run("scan", "--plan", plan)


@pytest.mark.parametrize("key,value,ok", [("max_body_kb", 48, True), ("max_body_kb", 49, False), ("max_body_kb", 0, False),
                                          ("max_files", 8, True), ("max_files", 7, False), ("max_steps", 1, True),
                                          ("max_steps", 0, False), ("max_steps", "16", False)])
def test_units_limits_validated(world, key, value, ok):
  # each units.* value is a positive int, max_body_kb <= 48, max_files >= 8; read live at each scan
  assert core.DEFAULT_CONFIG["units"] == {"max_body_kb": 25, "max_files": 10, "max_steps": 16}
  code, out = scan_with(world, **{key: value})
  assert (f"units.{key}" not in out) if ok else (code == 1 and f"units.{key}" in out), out


def test_units_limits_refuse_a_non_object_and_a_boolean(world):
  # `units` that is not an object is refused on one `units:` line; a JSON `true` is not the integer 1
  plan = graphed(world)
  code, out = scan_with(world, plan=plan, max_steps=True)
  assert code == 1 and "units: units.max_steps: must be a positive integer" in out and "(got True)" in out, out
  set_config(world, repo=REPO, units=5)
  code, out = world.run("scan", "--plan", plan)
  assert code == 1 and "units: `units` must be an object" in out, out


U01_STEP_END = ("   Implement `u01_fn(x: int) -> int` in `src/u01.ts`.\n   Run the same command; expected: PASS. "
                "Commit `test(S1): u01 empty` then `feat(S1): u01 empty`.\n")


def more_steps(*numbers):
  return "".join(f"{n}. Write the failing test `test_u01_{n}` in `tests/test_u01.py`:\n   {FENCE}python\n   def test_u01_{n}(): assert u01_fn({n}) == {n}\n   {FENCE}\n"
                 f"   Implement the `{n}` case of `u01_fn(x: int) -> int` in `src/u01.ts`, returning its input unchanged.\n" for n in numbers)


SCOPE = "| Scope paths | `src/u01.ts` (create), `tests/test_u01.py` (create) |"
OVER = {  # U01's section made one over the limit (nine Scope paths take Size L)
  "max_body_kb": [("| Objective | Queue exists. |", "| Objective | Queue " + "x" * 25_700 + " exists. |")],
  "max_files": [(SCOPE, SCOPE[:-2] + ", " + ", ".join(f"`src/more{n}.ts` (create)" for n in range(7)) + " |"),
                ("| Size | S |", "| Size | L |")],
  "max_steps": [(U01_STEP_END, U01_STEP_END + more_steps(2, 3))]}


@pytest.mark.parametrize("limit,setting,value", [("max_body_kb", 25, "bytes"), ("max_files", 8, 9), ("max_steps", 2, 3)])
def test_scan_refuses_an_unfiled_unit_over_a_limit(world, limit, setting, value):
  # U01 one over a valid limit: one problem line holds U01, the key and the value; once filed, none names U01
  plan = graphed(world, *OVER[limit])
  code, out = scan_with(world, plan=plan, **{limit: setting})
  lines = [l for l in out.splitlines() if f"units.{limit}" in l]
  assert code == 1 and len(lines) == 1 and "U01" in lines[0] and str(setting) in lines[0], out
  measured = {"max_body_kb": f"{len(body_of(world, 'U01').encode('utf-8')):,} bytes", "max_files": f"{value} Scope paths",
              "max_steps": f"{value} Steps"}[limit]
  assert lines[0].endswith(measured), lines[0]  # the measured value (bytes for max_body_kb), after the limit
  file_unit(world, "U01", 7)
  code, out = scan_with(world, plan=plan, **{limit: setting})
  assert code == 0 and not [l for l in out.splitlines() if "U01" in l and "units." in l], out


def test_scan_drops_the_bytes_warning(world):
  # the 24,576-byte warning goes; the 10-step and 0.40 fenced-share warnings stay
  plan = graphed(world, ("| Objective | Queue exists. |", "| Objective | Queue " + "x" * 21_300 + " exists. |"),
                 (U01_STEP_END, U01_STEP_END + more_steps(*range(2, 12))))
  code, out = scan_with(world, plan=plan)
  numbers = json.loads(find(world, "U01.json").read_text(encoding="utf-8"))  # scan numbers of the 25,000-byte unit with 11 Steps
  assert code == 0 and 24_576 < numbers["bytes"] <= 25_600 and numbers["steps"] == 11, out
  assert not any(w.startswith("bytes") for w in numbers["warnings"])
  assert "steps 11 > 10" in numbers["warnings"]
  assert "bytes" not in scan.WARN and scan.WARN["fenced_share"][0] == 0.40


@pytest.mark.parametrize("path,needle,present", [
  ("skills/plan/SKILL.md", "units.max_body_kb", True), ("skills/plan/SKILL.md", "--amend-units", True),
  ("skills/plan/SKILL.md", "10 behaviours", True), ("skills/plan/SKILL.md", "24,576", False),
  ("skills/plan/references/writing_plans.md", "units.max_files", True), ("skills/plan/references/writing_plans.md", "600", True),
  ("skills/plan/references/issue_template.md", "24,576", False), ("skills/plan/references/handoff_plan.md", "24,576", False),
  ("skills/plan/references/handoff_plan.md", "units.max_steps", True)])
def test_plan_documents_state_the_units_limits(path, needle, present):
  # the splitting rule and references read units.* in place of 1.2's 24,576 bytes and eight Scope paths
  assert (needle in " ".join((ROOT / path).read_text(encoding="utf-8").split())) is present


def test_units_max_steps_caps_behaviours():
  # §3.1: units.max_steps caps a 1.3.1 unit's B<n> lines and more than 10 behaviours is a split candidate
  fold = lambda path: " ".join((ROOT / path).read_text(encoding="utf-8").split())
  row = next(l for l in (ROOT / "skills/plan/references/handoff_config.md").read_text(encoding="utf-8").splitlines()
             if l.startswith("| `units.max_steps` |"))
  skill, ref, plans = (fold(f"skills/plan/{p}") for p in ("SKILL.md", "references/handoff_plan.md", "references/writing_plans.md"))
  assert row.startswith("| `units.max_steps` | `16` |") and "`B<n>`" in row and "Steps" not in row
  assert "over 10 behaviours" in skill and "over 10 Steps" not in skill
  assert "over 10 behaviours" in ref and "over 10 Steps" not in ref
  assert "`units.max_steps` (16 behaviours)" in plans and "(16 Steps)" not in plans
