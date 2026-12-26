# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U121's pins of the 1.3.1 unit form (1.3.1 design sections 3.1 and 3.2).

"""U121: `graph` parses and renders a 1.3.1 unit (a `Behaviours` section), `body.behaviours` and `body.form` read a
rendered body, `scan` gains the `behaviour` rule and counts behaviours where it counted Steps, the post-mortem's planned
steps count behaviours and `tdd-order` skips a 1.3.1 body; a 1.3.0 plan is read as in 1.3, case beside case."""

import hashlib
import json

import pytest
import superegm as core
from superegm import atomic_write, body, graph as graph_mod, tdd_order

from conftest import REPO, set_config
from test_plan import UNITS, body_of, file_unit, find, graph, planned, section, store_root

ITEM_1 = "Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)"
ITEM_1_130 = "The test for each Step was committed before its implementation (checked by superegm tdd-order)"
BEHAVIOURS = "- B1: an empty input — returns 0 (§3.2)\n- B2: a negative input — exits 1 (§3.2)"
HEADINGS_131 = ["## Objective", "## Interfaces", "## Definition of done", "## Global constraints",
                "## Behaviours", "## Decide before build", "## Scope, order and risk"]
HEADINGS_130 = ["## Objective", "## Interfaces", "## Definition of done", "## Global constraints",
                "## Review focus (this unit)", "## Steps", "## Decide before build", "## Scope, order and risk"]


def section_131(uid, title, behaviours=BEHAVIOURS, blocked="none", decide="- none", item_1=ITEM_1, **kwargs):
  """A plan section of a 1.3.1 unit: `section`'s, its item 1 and its Review focus and Steps replaced by `Behaviours`."""
  text = section(uid, title, blocked, decide=decide, **kwargs).replace(ITEM_1_130, item_1)
  return text.split("Review focus (this unit)\n")[0] + f"Behaviours\n{behaviours}\n\nDecide before build\n{decide}\n"

HEAD = "<!-- superegm:handoff=h unit=U01 spec=abc -->\n# U01 — t\n\n"
STEPS = "## Steps\n1. Write the failing test `test_a` in `tests/test_a.py`:\n   Implement `a()` in `src/a.py`.\n"


@pytest.mark.parametrize("sections, behaviours, form", [
    ("## Behaviours\n- B1: an empty input — returns 0 (§3.2)\n- B2: a negative input — exits 1 (§3.2)\n",
     [("B1", "an empty input — returns 0 (§3.2)"), ("B2", "a negative input — exits 1 (§3.2)")], "1.3.1"),
    ("## Behaviours\n- none: a prose-only unit\n", [], "1.3.1"),
    ("## Review focus (this unit)\n- U01: x — y; pinned by `test_a`\n\n" + STEPS, [], "1.3.0"),
    ("## Behaviours\n\n" + STEPS, [], "1.3.0"),  # an empty heading a template left
    ("## Notes\n- B1: misplaced — not a behaviour (§3.2)\n\n" + STEPS, [], "1.3.0"),
])
def test_behaviours_and_form_read_a_body(sections, behaviours, form):
    # §3.2: a body is 1.3.1 when its `## Behaviours` section holds a `- B<n>:` or `- none:` line; every other body is 1.3.0
    text = HEAD + sections + "\n## Decide before build\n- none\n"
    assert body.behaviours(text) == behaviours
    assert body.form(text) == form


def test_graph_renders_a_1_3_1_unit(world):
    # a plan of U01 (Steps, 1.3's item 1) and U02 (`Behaviours` with B1 and B2, §3.1's item 1) graphs with the built-in templates
    units = (UNITS[0], section_131("U02", "Worker", blocked="U01"))
    spec, sha, plan, card = planned(world, units)
    code, out = graph(world, plan, card)
    assert code == 0, out
    u01, u02 = body_of(world, "U01"), body_of(world, "U02")
    assert [l for l in u02.splitlines() if l.startswith("## ")] == HEADINGS_131
    assert f"\n1. {ITEM_1}\n" in u02 and "\n## Behaviours\n- B1: " in u02
    assert body.form(u02) == "1.3.1" and [b for b, _ in body.behaviours(u02)] == ["B1", "B2"]
    assert [l for l in u01.splitlines() if l.startswith("## ")] == HEADINGS_130 and body.form(u01) == "1.3.0"
    assert "{{behaviours}}" in graph_mod.BODY_TEMPLATE_BEHAVIOURS
    assert hashlib.sha256(graph_mod.BODY_TEMPLATE.encode()).hexdigest() == "f139ca25e0aad6ee1f5e14316e79de52e4df2c3aefbabcddc78b6754ed5834e0"


# a repository template serving both forms: `BODY_TEMPLATE` and a `## Behaviours` section holding `{{behaviours}}`
DUAL_TEMPLATE = graph_mod.BODY_TEMPLATE.replace("## Decide before build", "## Behaviours\n{{behaviours}}\n\n## Decide before build")
PLANS = {  # the plan's units by the forms they are of
    frozenset({"1.3.0"}): lambda: (UNITS[0], UNITS[1], UNITS[2]),
    frozenset({"1.3.1"}): lambda: (section_131("U01", "Queue"), section_131("U02", "Worker", blocked="U01")),
    frozenset({"1.3.0", "1.3.1"}): lambda: (UNITS[0], section_131("U02", "Worker", blocked="U01")),
}


def use_template(world, text):
    (world.repo / ".superegm/body.md").write_text(text, encoding="utf-8")
    set_config(world, repo=REPO, issue_template=".superegm/body.md")


@pytest.mark.parametrize("lacks, forms, refused", [
    (["{{behaviours}}"], {"1.3.1"}, "{{behaviours}}"),
    (["{{behaviours}}"], {"1.3.0"}, None),                   # a 1.3 template keeps working for a 1.3.0 plan
    (["{{steps}}", "{{review_focus}}"], {"1.3.1"}, None),    # a 1.3.1 template need not hold them
    (["{{steps}}"], {"1.3.0"}, "{{steps}}"),
    (["{{steps}}"], {"1.3.0", "1.3.1"}, "{{steps}}"),
    (["{{behaviours}}"], {"1.3.0", "1.3.1"}, "{{behaviours}}"),
])
def test_template_check_reads_the_forms_it_renders(world, lacks, forms, refused):
    # graph --plan with a repository issue_template holding every placeholder but `lacks`, over a plan whose units are of `forms`
    template = DUAL_TEMPLATE
    for name in lacks:
        template = template.replace(name, "")
    units = PLANS[frozenset(forms)]()
    spec, sha, plan, card = planned(world, units)
    use_template(world, template)
    code, out = graph(world, plan, card)
    if refused is None:
        assert code == 0, out
    else:
        assert code == 1 and refused in out, out


def test_template_check_reads_the_forms_of_the_unfiled_units(world):
    # U01 (1.3.0) is filed, U02 (1.3.1) is not: a filed unit renders from its unit file, not the template,
    # so a template of 1.3.1 only (no `{{steps}}`, no `{{review_focus}}`) renders no 1.3.0 unit and is accepted
    spec, sha, plan, card = planned(world, PLANS[frozenset({"1.3.0", "1.3.1"})]())
    assert graph(world, plan, card)[0] == 0
    file_unit(world, "U01", 7)
    use_template(world, DUAL_TEMPLATE.replace("{{steps}}", "").replace("{{review_focus}}", ""))
    code, out = graph(world, plan, card)
    assert code == 0, out
    assert body.form(body_of(world, "U01")) == "1.3.0" and body.form(body_of(world, "U02")) == "1.3.1"


B1 = "- B1: an empty input — returns 0 (§3.2)"
RUN_ITEM = "2. Run `pytest tests/test_u02.py -q` — the module's cases pass\n"
U02_TEST = ", `tests/test_u02.py` (create)"


def u02_with(lines, run_item=True, test_scope="tests/test_u02.py"):
    """U02 a 1.3.1 unit with Behaviours `lines`, a DoD `Run` item or only `CI green on the head`, `test_scope` (modify) in its Scope or none."""
    text = section_131("U02", "Worker", "\n".join(lines), blocked="U01")
    assert RUN_ITEM in text and U02_TEST in text
    text = text.replace(U02_TEST, f", `{test_scope}` (modify)" if test_scope else "")
    if not run_item:
        text = text.replace(RUN_ITEM, "").replace("3. Exists", "2. Exists").replace("4. CI green", "3. CI green")
    return text


def scanned(world, units):
    """`units` graphed (exit 0), then scanned: the scan's output lines."""
    spec, sha, plan, card = planned(world, units)
    assert graph(world, plan, card)[0] == 0
    return world.run("scan", "--plan", plan)[1].splitlines()


@pytest.mark.parametrize("lines, run_item, test_scope, refused", [
    ([B1, "- B2: a negative input — exits 1 (§3.2)"], True, "tests/test_u02.py", False),
    ([B1, "- B2 a negative input — exits 1 (§3.2)"], True, "tests/test_u02.py", True),   # malformed
    ([B1, "- B3: a negative input — exits 1 (§3.2)"], True, "tests/test_u02.py", True),   # id out of sequence
    (["- B1: an empty input — returns 0"], True, "tests/test_u02.py", True),              # no (§…) citation
    ([B1, "- none: nothing new"], True, "tests/test_u02.py", True),                       # none beside a B<n> line
    ([B1], False, "tests/test_u02.py", True),                                             # no DoD Run item
    ([B1], True, "tests/unit", True),                                                     # a directory names no test file
    ([B1], True, None, True),                                                             # no test file in Scope
    (["- none: a prose-only unit"], False, None, False),
    (["- B1: (§3.2)"], True, "tests/test_u02.py", True),                                  # neither a situation nor an outcome
    (["- B1: returns 0 (§3.2)"], True, "tests/test_u02.py", True),                        # no ` — ` between situation and outcome
    (["- B1: see (§3.2) for details — returns 0"], True, "tests/test_u02.py", True),      # the citation does not end the line
    ([B1, "  - B2: a negative input — exits 1 (§3.2)"], True, "tests/test_u02.py", True),  # an indented line, which body.behaviours skips
    (["- B1 an empty input — returns 0 (§3.2)"], True, "tests/test_u02.py", True),        # every line malformed: the body reads 1.3.0, the unit is 1.3.1
])
def test_scan_behaviour_rule(world, lines, run_item, test_scope, refused):
    # U02 a 1.3.1 unit with these Behaviours lines, a DoD `Run` item or only `CI green on the head`, and `test_scope` (modify) in its Scope or none;
    # U01 a clean 1.3.0 unit; graphed (exit 0), then scanned: problems, scan's output lines
    problems = scanned(world, (UNITS[0], u02_with(lines, run_item, test_scope)))
    assert not any(": U01: " in p for p in problems)
    assert any(p.startswith("behaviour: U02: ") for p in problems) is refused, problems
    assert not any(p.split(":", 1)[0] in ("review-focus", "review-focus-test", "step-group", "step-scope") and ": U02: " in p for p in problems)


def test_scan_refuses_a_body_whose_form_differs_from_its_unit(world):
    # a repository template with `{{review_focus}}`, `{{steps}}` and `{{behaviours}}` each under its own heading, over U01 (Steps) and U02 (Behaviours, clean under the `behaviour` rule):
    # dual: graph and scan of that plan; moved: the same with `{{behaviours}}` under `## Notes` instead of `## Behaviours`
    spec, sha, plan, card = planned(world, (UNITS[0], u02_with([B1, "- B2: a negative input — exits 1 (§3.2)"])))
    use_template(world, DUAL_TEMPLATE)
    assert graph(world, plan, card)[0] == 0
    dual_scan_code, dual_scan_out = world.run("scan", "--plan", plan)
    dual_u01, dual_u02 = body_of(world, "U01"), body_of(world, "U02")
    use_template(world, DUAL_TEMPLATE.replace("## Behaviours\n{{behaviours}}", "## Notes\n{{behaviours}}"))
    assert graph(world, plan, card)[0] == 0
    moved_scan_code, moved_scan_out = world.run("scan", "--plan", plan)
    moved_u02 = body_of(world, "U02")
    assert not any(l.strip() for l in body.sections(dual_u02)["Steps"] + body.sections(dual_u02)["Review focus (this unit)"])
    assert not any(l.strip() for l in body.sections(dual_u01)["Behaviours"])
    assert body.form(dual_u02) == "1.3.1" and body.form(dual_u01) == "1.3.0" and dual_scan_code == 0, dual_scan_out
    assert body.form(moved_u02) == "1.3.0" and moved_scan_code == 1
    assert any(": U02: " in l for l in moved_scan_out.splitlines())
    assert any(l.startswith("form: U02: ") for l in moved_scan_out.splitlines()) and not any(": U01: " in l for l in moved_scan_out.splitlines())


def test_scan_counts_behaviours_as_steps(world):
    # U02 a 1.3.1 unit with B1, B2 and B3, U01 a 1.3.0 unit with one Step; scan with units.max_steps 2
    # numbers: plan/scan/<unit>.json per unit; out, code: scan's output and exit
    three = [B1, "- B2: a negative input — exits 1 (§3.2)", "- B3: a large input — exits 2 (§3.2)"]
    spec, sha, plan, card = planned(world, (UNITS[0], u02_with(three)))
    assert graph(world, plan, card)[0] == 0
    set_config(world, repo=REPO, units={**core.DEFAULT_CONFIG["units"], "max_steps": 2})
    code, out = world.run("scan", "--plan", plan)
    numbers = {uid: json.loads(find(world, f"{uid}.json").read_text(encoding="utf-8")) for uid in ("U01", "U02")}
    assert numbers["U02"]["steps"] == 3 and numbers["U01"]["steps"] == 1
    assert any(l.startswith("units-limit: U02: units.max_steps 2 is exceeded") for l in out.splitlines())
    assert not any(l.startswith("units-limit: U01: ") for l in out.splitlines()) and code == 1


def test_postmortem_plan_table_counts_behaviours(world):
    # a graphed handoff of U01 (1.3.0, one Step) and U02 (1.3.1, B1 to B3); `superegm postmortem --handoff <id>`;
    # planned: the "planned steps" cell per unit of postmortem.md's plan table
    three = [B1, "- B2: a negative input — exits 1 (§3.2)", "- B3: a large input — exits 2 (§3.2)"]
    spec, sha, plan, card = planned(world, (UNITS[0], u02_with(three)))
    assert graph(world, plan, card)[0] == 0
    hid = json.loads(find(world, "state.json").read_text(encoding="utf-8"))["handoff_id"]
    atomic_write(store_root(world) / "handoffs" / f"{hid}.json", {"id": hid, "spec": str(spec), "opened_at": None, "closed_at": None})  # the opening `approve-spec` writes
    code, out = world.run("postmortem", "--handoff", hid)
    assert code == 0, out
    report = find(world, "postmortem.md").read_text(encoding="utf-8")
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")]
            for line in report.split("## Plan against actual\n", 1)[1].split("\n## ", 1)[0].splitlines() if line.startswith("|")]
    planned_steps = {row[0]: row[rows[0].index("planned steps")] for row in rows[2:]}
    assert planned_steps == {"U01": "1", "U02": "3"}


BODY_131 = ("## Definition of done\n1. Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)\n"
            "2. Run `pytest tests/unit/test_x.py -q` — passes\n\n## Behaviours\n- B1: an empty input — returns 0 (§3.2)\n")
BODY_130 = "## Steps\n1. Write the failing test `test_a` in `tests/unit/test_x.py`:\n   Implement `a()` in `src/x.py`.\n"


@pytest.mark.parametrize("commits", [
    [],
    [("wip", ["src/x.py", "tests/unit/test_x.py"])],
    [("feat(S1): a", ["src/x.py"]), ("test(S1): a", ["src/x.py"])],  # a test(S<n>) subject touching source
])
def test_tdd_order_skips_a_1_3_1_body(commits):
    # §3.2: a 1.3.1 body is skipped whole, the test(S<n>) path check included; a 1.3.0 body keeps 1.3's failures
    assert tdd_order.check(BODY_131, commits) == []
    assert tdd_order.check(BODY_130, [("feat(S1): a", ["src/x.py"])]) == ["S1: no test(S1) commit touches tests/unit/test_x.py"]
