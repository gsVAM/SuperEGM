# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U124's pins of fixes outside Scope (1.3.1 design section 5, with section 4.2's steps 2 to 5 and section 4.4's Astra brief line).

"""U124: in a 1.3.1 body a changed path outside Scope that the PR body's `### Fixes` declares is no Scope finding
when it modifies ordinary product source no open unit owns and its command fails on a head clone with only that
file restored to the merge base and passes on the head; every excluded path is the reasoned Scope finding; a 1.3.0
body ignores `### Fixes`. Fixtures: conftest's `world`, test_foreman's `prepared` and test_u123's gate helpers."""

import json
import re
from pathlib import Path

import pytest

import superegm as core
import test_foreman
from conftest import set_config
from test_foreman import UNIT, prepared
from test_u123 import FOREMAN_LINE_RE, body_130, body_131, builder_worktree, collected, on_path, precheck, section_with

FIX_TEST = "tests/unit/test_fix.py"
FIX_DOD = f"pytest {FIX_TEST} -q"
BILLING = "src/app/billing.py"
SCOPE = ((FIX_TEST, "create"),)
BUG, FIXED = 'STATE = "bug"\n', 'STATE = "fixed"\n'  # a declared file's base and head text, valid Python either way
NOT_SOURCE = "not ordinary source code; a fix may not touch it"


def tests_text(bug_path=BILLING):
    """tests/unit/test_fix.py as the head adds it: test_bug and test_rounding fail with their file holding `bug` and
    pass with it `fixed`; test_unrelated passes either way; test_still_red fails everywhere; test_skips skips on the
    head and fails with the file restored; test_hangs sleeps where billing.py is restored; test_base_ok passes on the
    base; test_f<i> as test_rounding for src/app/f<i>.py."""
    return (
        "import time\nfrom pathlib import Path\n\nimport pytest\n\n\n"
        "def fixed(path):\n    return 'fixed' in Path(path).read_text(encoding='utf-8')\n\n\n"
        f"def test_bug():\n    assert fixed({bug_path!r})\n\n\n"
        f"def test_rounding():\n    assert fixed({BILLING!r})\n\n\n"
        "def test_unrelated():\n    assert True\n\n\n"
        "def test_still_red():\n    assert False\n\n\n"
        f"def test_skips():\n    assert fixed({BILLING!r})\n    pytest.skip('later')\n\n\n"
        f"def test_hangs():\n    if not fixed({BILLING!r}):\n        time.sleep(60)\n    assert fixed({BILLING!r})\n\n\n"
        "def test_base_ok():\n    assert True\n"
        + "".join(f"\n\ndef test_f{i}():\n    assert fixed('src/app/f{i}.py')\n" for i in range(1, 7)))


def pr_body_with(fixes=(), behaviours_map=None, dod=(FIX_DOD,)):
    """The builder's PR body: each DoD `Run` item pasted, the `### Behaviours` map when given, then `### Fixes`."""
    text = "U01\n\n" + "".join(f"### DoD {i}\n```\n$ {cmd}\nok\n```\n\n" for i, cmd in enumerate(dod, 2))
    if behaviours_map is not None:
        text += f"### Behaviours\n```\n{behaviours_map}\n```\n\n"
    if fixes:
        text += "### Fixes\n```\n" + "\n".join(fixes) + "\n```\n\n"
    return text + "Closes #2\n"


def fix_world(world, tmp_path, monkeypatch, fixes=(), *, base=None, head=None, scope=SCOPE, body=None, bug_path=BILLING,
              behaviours_map=None, extra_sections="", before=None, dod=(FIX_DOD,), **kw):
    """U01's round prepared on its head: a 1.3.1 body (B1, the DoD `Run` items `dod`, by default
    `pytest tests/unit/test_fix.py -q`) unless `body`, Scope `scope`, the base holding `base`, the head adding
    tests/unit/test_fix.py and writing `head` (None deletes), the PR body declaring `fixes`; `extra_sections` follow
    U01's in the plan."""
    on_path(tmp_path, monkeypatch)
    monkeypatch.setattr(test_foreman, "BODY", body if body is not None else body_131(("B1",), dod))
    monkeypatch.setattr(test_foreman, "SECTION", section_with(scope) + extra_sections)
    units = {**core.DEFAULT_CONFIG["units"], "max_steps": 16}
    monkeypatch.setattr(test_foreman, "set_config", lambda w, **c: set_config(w, **c, units=units))
    if before is not None:
        before()
    return prepared(world, tmp_path, monkeypatch, commits=[("feat: the unit", {FIX_TEST: tests_text(bug_path), **(head or {})})],
                    base_files=base or {}, pr_body=pr_body_with(fixes, behaviours_map, dod), **kw)


def naming(found, path):
    """`<location> | <claim>` of each finding that names `path`."""
    return [f"{location} | {claim}" for location, claim in found if path in location or path in claim]


@pytest.mark.parametrize("path, routed", [
    ("src/app/billing.py", True), ("lib/builder_setup.py", True), ("src/confirm.py", True), ("src/app_config.py", True),
    ("web/src/view.tsx", True), ("cmd/server/main.go", True), ("Sources/App/Store.swift", True),
    ("setup.py", False), ("settings.py", False), ("config.py", False), ("karma.conf.js", False), ("vite.config.ts", False),
    ("jest.setup.js", False), ("setupTests.js", False), ("myproj/settings/test.py", False),
    ("config/environments/test.rb", False), ("Conf/app.py", False), ("src/SETUP.py", False),
    (".github/scripts/check.py", False), (".eslintrc.js", False), ("src/.hidden/x.py", False),
    ("docs/build.py", False), ("README.md", False), ("src/app/data.json", False),
    ("tests/helpers/util.py", False), ("conftest.py", False), ("src/app/util_test.go", False),
    ("Tests/helpers/util.py", False), ("Tests/AppTests/StoreTests.swift", False), ("src/Conftest.py", False),
])
def test_only_ordinary_product_source_takes_the_fix_route(world, tmp_path, monkeypatch, path, routed):
    # U01's 1.3.1 body (Scope: tests/unit/test_fix.py, DoD `Run `pytest tests/unit/test_fix.py -q``); the base holds
    # `path`, the head modifies it, and the PR body's `### Fixes` declares `<path>: pytest tests/unit/test_fix.py::test_bug -q
    # — <bug>`, a test that fails with `path` restored to the merge base and passes on the head; `located` is
    # `<location> | <claim>` per foreman finding of `superegm collect` that names `path`; `ran` whether the command ran
    w = fix_world(world, tmp_path, monkeypatch, [f"{path}: pytest {FIX_TEST}::test_bug -q — the state reads bug"],
                  base={path: BUG}, head={path: FIXED}, bug_path=path)
    found, _ = collected(world, w)
    located = naming(found, path)
    outputs = w.dir / "r1" / "fix"
    ran = outputs.is_dir() and any(outputs.iterdir())
    reason = "changed path outside Scope paths (not ordinary source code; a fix may not touch it)"
    assert located == ([] if routed else [f"{path} | {reason}"])
    assert ran is routed


OTHER = "2026-12-01-other-a1b2c3"
U07_SCOPE = ((BILLING, "modify"), ("tests/unit/test_bill.py", "create"))


def u07_section(scope=U07_SCOPE):
    """U07 of this handoff, after U01 in the plan: U01's section renamed, its Scope `scope`."""
    text = section_with(scope).replace("U01", "U07").replace("Hooks", "Billing").replace("hook() -> None", "bill() -> None")
    return "\n" + text


def edit_json(path, change):
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    change(data)
    core.atomic_write(path, data)


def other_handoff(w, scope_path, *, landed=False, closed=False):
    """Handoff OTHER beside this one in the store: its row, `handoff_units.json` (U03's Scope `scope_path`) and
    `state.json` (U03 landed in its saved status when `landed`), closed when `closed`."""
    closed_at = "2026-12-02T00:00:00Z" if closed else None
    core.atomic_write(w.st.path("handoffs", OTHER), {"id": OTHER, "spec": "docs/other.md", "opened_at": "2026-12-01T00:00:00Z",
                                                     "closed_at": closed_at})
    hs = core.handoff_store(w.st, OTHER)
    core.atomic_write(hs.path("units"), {"units": {"U03": {"scope": [{"path": scope_path, "action": "modify"}]}}})
    core.atomic_write(hs.path("state"), {"handoff_id": OTHER, "closed_at": closed_at, "units": {"U03": {"number": 5}},
                                         **({"status": {"units": {"U03": {"landed": True}}}} if landed else {})})


def owned_by(w, owner):
    """The store as `owner` reads: U07's saved status in this handoff, or the other handoff's files."""
    state = w.st.path("state")
    if owner.endswith(", landed in the saved status"):
        edit_json(state, lambda s: s.setdefault("status", {}).setdefault("units", {}).update({"U07": {"landed": True}}))
    elif "merged on GitHub" in owner:
        edit_json(state, lambda s: s["units"].update({"U07": {"number": 9, "pr": {"number": 71, "merged_at": "2026-11-02T00:00:00Z"}}}))
    elif OTHER in owner:
        other_handoff(w, "src/app" if "directory" in owner else BILLING, landed="landed in its saved status" in owner,
                      closed="closed handoff" in owner)


@pytest.mark.parametrize("owner, reason", [
    ("U07 of this handoff, not landed in the saved status", "in U07's Scope; post the bug to the message board"),
    ("U07 of this handoff, landed in the saved status", None),
    ("U07 of this handoff, merged on GitHub with no saved status yet", "in U07's Scope; post the bug to the message board"),
    (f"U03 of the open handoff {OTHER}, not landed", f"in {OTHER}/U03's Scope; name it in your status comment"),
    (f"U03 of the open handoff {OTHER}, through a directory Scope path above the file", f"in {OTHER}/U03's Scope; name it in your status comment"),
    (f"U03 of the open handoff {OTHER}, landed in its saved status", None),
    (f"U03 of the closed handoff {OTHER}", None),
])
def test_a_fix_may_not_touch_a_file_an_open_unit_owns(world, tmp_path, monkeypatch, owner, reason):
    # as Step 1 with path src/app/billing.py, which `owner`'s Scope holds (its handoff's `handoff_units.json`; landed is
    # `report.unit_view(state, unit)["landed"]` of its handoff's `state.json`); `prechecked` is the same reading of the
    # lines `superegm precheck --unit U01 --pr-body <file>` prints in the builder's worktree on the same head
    fixes = [f"{BILLING}: pytest {FIX_TEST}::test_bug -q — rounds half down"]
    w = fix_world(world, tmp_path, monkeypatch, fixes, base={BILLING: BUG}, head={BILLING: FIXED},
                  extra_sections=u07_section() if owner.startswith("U07") else "")
    owned_by(w, owner)
    builder_worktree(world, tmp_path, monkeypatch, w)
    _, _, checked = precheck(world, w, tmp_path, pr_body_with(fixes))
    prechecked = naming(checked, BILLING)
    monkeypatch.chdir(world.repo)
    located = naming(collected(world, w)[0], BILLING)
    assert located == ([] if reason is None else [f"src/app/billing.py | changed path outside Scope paths ({reason})"])
    assert prechecked == located


def scope_and_fix(found):
    """`<location> | <claim>` of every Scope and `fix:` finding."""
    return [f"{location} | {claim}" for location, claim in found
            if claim.startswith(("changed path outside Scope paths", "fix: "))]


RED = f"pytest {FIX_TEST}::test_still_red -q — rounds half down"
DECLARES_NOTHING = {
    "the declared path is in Scope as planned; its command fails everywhere":
        dict(fixes=[f"{BILLING}: {RED}"], base={BILLING: BUG}, head={BILLING: FIXED}, scope=SCOPE + ((BILLING, "modify"),)),
    "the declared path is unchanged by the pull request; its command fails everywhere":
        dict(fixes=[f"{BILLING}: {RED}"], base={BILLING: BUG}),
    "the pull request creates the declared path src/app/new_mod.py":
        dict(fixes=[f"src/app/new_mod.py: {RED}"], head={"src/app/new_mod.py": FIXED}),
    "the pull request deletes the declared path src/app/old_mod.py":
        dict(fixes=[f"src/app/old_mod.py: {RED}"], base={"src/app/old_mod.py": BUG}, head={"src/app/old_mod.py": None}),
    "the pull request modifies src/app/billing.py and declares no fix":
        dict(base={BILLING: BUG}, head={BILLING: FIXED}),
    "a 1.3.0 body (Steps, the tdd-order item 1); the head modifies src/app/billing.py, declared with test_still_red":
        dict(fixes=[f"{BILLING}: {RED}"], base={BILLING: BUG}, head={BILLING: FIXED}, body=body_130(FIX_TEST, (FIX_DOD,))),
    "the pull request renames the declared path src/app/moved.py into Scope":
        dict(fixes=[f"src/app/moved.py: {RED}"], base={"src/app/moved.py": BUG * 20},
             head={"src/app/moved.py": None, "src/app/new_place.py": BUG * 20}, scope=SCOPE + (("src/app/new_place.py", "create"),)),
    "the unit's Scope names no test file as a file; an unchanged test outside it pins the fix":
        dict(fixes=[f"{BILLING}: pytest {FIX_TEST}::test_rounding -q — rounds half down"], base={BILLING: BUG, FIX_TEST: tests_text()},
             head={BILLING: FIXED}, scope=(("docs/notes.md", "modify"),)),
}


@pytest.mark.parametrize("case, expected", [
    ("the declared path is in Scope as planned; its command fails everywhere", []),
    ("the declared path is unchanged by the pull request; its command fails everywhere", []),
    ("the pull request creates the declared path src/app/new_mod.py",
     ["src/app/new_mod.py | changed path outside Scope paths (created or deleted; a fix modifies an existing file)"]),
    ("the pull request deletes the declared path src/app/old_mod.py",
     ["src/app/old_mod.py | changed path outside Scope paths (created or deleted; a fix modifies an existing file)"]),
    ("the pull request modifies src/app/billing.py and declares no fix", ["src/app/billing.py | changed path outside Scope paths"]),
    ("a 1.3.0 body (Steps, the tdd-order item 1); the head modifies src/app/billing.py, declared with test_still_red",
     ["src/app/billing.py | changed path outside Scope paths"]),
    ("the pull request renames the declared path src/app/moved.py into Scope",
     ["src/app/moved.py | changed path outside Scope paths (created or deleted; a fix modifies an existing file)"]),
    ("the unit's Scope names no test file as a file; an unchanged test outside it pins the fix",
     ["src/app/billing.py | changed path outside Scope paths"]),
])
def test_a_fixes_line_that_declares_nothing(world, tmp_path, monkeypatch, case, expected):
    # as Step 1; `located` holds every Scope and `fix:` finding of `superegm collect`
    kw = dict(DECLARES_NOTHING[case])
    w = fix_world(world, tmp_path, monkeypatch, kw.pop("fixes", ()), **kw)
    located = scope_and_fix(collected(world, w)[0])
    assert located == expected


OTHER_TEST = "tests/unit/test_other.py"


@pytest.mark.parametrize("command, expected", [
    (f"pytest {FIX_TEST}::test_rounding -q", []),
    (f"pytest {OTHER_TEST}::test_rounding -q", []),
    ("pytest tests/unit -k test_rounding -q", []),
    (f"pytest {FIX_TEST}::test_rounding -q | tee out.txt",
     [f"src/app/billing.py | fix: src/app/billing.py command refused (…): pytest {FIX_TEST}::test_rounding -q ¦ tee out.txt"]),
])
def test_a_fix_command_is_admitted_by_check_command_alone(world, tmp_path, monkeypatch, command, expected):
    # §5 (the owner's note on astra-2-1 and astra-2-2): with a DoD `Run` item and a test file in Scope the route opens,
    # and each command is admitted by §4.2 step 2's `check_command` alone, never by a token naming a Scope test path
    # (whether the test lives in Scope is the reviewers', §4.4); the base holds tests/unit/test_other.py, outside Scope
    # and unchanged, whose test_rounding fails with billing.py restored and passes on the head
    w = fix_world(world, tmp_path, monkeypatch, [f"{BILLING}: {command} — rounds half down"],
                  base={BILLING: BUG, OTHER_TEST: tests_text()}, head={BILLING: FIXED})
    located = [re.sub(r"command refused \(.*?\): ", "command refused (…): ", line) for line in scope_and_fix(collected(world, w)[0])]
    assert located == expected


@pytest.mark.parametrize("path, shown", [("src/@acme/setup.py", "src/@ acme/setup.py"), ("src/a | b/setup.py", "src/a ¦ b/setup.py")])
def test_an_excluded_declared_path_is_masked(world, tmp_path, monkeypatch, path, shown):
    # §5: every declared path is masked as §4.2's claims are, an excluded one's Scope finding included, so a mention or a
    # ` | ` in it neither splits the finding's line nor makes the review unpostable
    w = fix_world(world, tmp_path, monkeypatch, [f"{path}: pytest {FIX_TEST}::test_bug -q — the state reads bug"],
                  base={path: BUG}, head={path: FIXED}, bug_path=path)
    assert scope_and_fix(collected(world, w)[0]) == [f"{shown} | changed path outside Scope paths ({NOT_SOURCE})"]


B = "src/app/billing.py: pytest tests/unit/test_fix.py::{} -q — rounds half down"


@pytest.mark.parametrize("fixes, expected", [
    ([B.format("test_rounding")], []),
    ([B.format("test_unrelated")], ["fix: src/app/billing.py passes … (pytest tests/unit/test_fix.py::test_unrelated -q)"]),
    ([B.format("test_still_red")], ["fix: src/app/billing.py fails on the head (pytest tests/unit/test_fix.py::test_still_red -q)"]),
    ([B.format("test_skips")], ["fix: src/app/billing.py ran no passing test (pytest tests/unit/test_fix.py::test_skips -q)"]),
    (["src/app/billing.py: pytest tests/unit/test_fix.py::test_rounding -q; true — rounds half down"],
     ["fix: src/app/billing.py command refused (…): pytest tests/unit/test_fix.py::test_rounding -q; true"]),
    ([f"src/app/f{i}.py: pytest tests/unit/test_fix.py::test_f{i} -q — off by one" for i in range(1, 7)],
     ["fix: src/app/f6.py command refused (…): pytest tests/unit/test_fix.py::test_f6 -q"]),
    ([B.format("test_hangs")], ["fix: src/app/billing.py timed out … (pytest tests/unit/test_fix.py::test_hangs -q)"]),
    (["src/@acme/util.py: pytest tests/unit/test_fix.py::test_unrelated -q — trims"],
     ["fix: src/@ acme/util.py passes … (pytest tests/unit/test_fix.py::test_unrelated -q)"]),
])
def test_the_fix_test_fails_with_only_its_file_restored_and_passes_on_the_head(world, tmp_path, monkeypatch, fixes, expected):
    # as Step 1, each declared path modified by the head; test_rounding and test_f<i> fail with their file restored and
    # pass on the head, test_unrelated passes either way, test_still_red fails on the head, test_skips skips on the head,
    # test_hangs outlasts the deadline in the restored clone;
    # B1 maps a test that passes on the base; `…` is the builder's wording
    paths = [line.split(": ", 1)[0] for line in fixes]
    hangs = any("test_hangs" in line for line in fixes)
    w = fix_world(world, tmp_path, monkeypatch, fixes, base={p: BUG for p in paths}, head={p: FIXED for p in paths},
                  behaviours_map=f"B1: pytest {FIX_TEST}::test_base_ok -q", **({"foreman": {"run_timeout_minutes": 0.25}} if hangs else {}))
    found, lines = collected(world, w)
    round_dir = w.dir / "r1"
    fix_claims = [claim for _, claim in found if claim.startswith("fix: ")]
    run_locations = [location for location, claim in found if claim.startswith("fix: ") and location.startswith("fix/")]
    refused_locations = {location for location, claim in found if claim.startswith("fix: ") and not location.startswith("fix/")}
    behaviour_lines = [line for line in lines if " | behaviour: " in line]
    fix_lines = [line for line in lines if " | fix: " in line]
    assert behaviour_lines  # B1 passes on the base
    assert len(fix_claims) == len(expected)
    assert all(re.fullmatch(re.escape(e).replace("…", ".*"), c) for c, e in zip(fix_claims, expected))
    assert all((round_dir / loc).is_file() for loc in run_locations) and refused_locations <= {"src/app/billing.py", "src/app/f6.py"}
    assert all(lines.index(b) < lines.index(f) for b in behaviour_lines for f in fix_lines)


def round_1_posted(world, kw, location, claim, outcome="revise", seen=None):
    """Round 1 of U01's head review posted with foreman-1-1 at `location` claiming `claim`, its outcome `outcome`;
    `seen`, when given, takes `launch_builder.failing_head_rounds` read right after it."""
    def post():
        st0, card0, _ = test_foreman.seed(world, **{**kw, "rounds": [{**test_foreman.POSTED_R1, "outcome": outcome}]})
        test_foreman.open_head_review(world, st0, card0, "0" * 40, {
            "change-review": "", "foreman": f"foreman-1-1 | high | {location} | regression: no | {claim}\n"})
        if seen is not None:
            from superegm.launch_builder import failing_head_rounds
            seen.append(failing_head_rounds(st0, UNIT))
    return post


def round_2_open_claims(world, w):
    """Round 2 collected: the claims of its open foreman findings."""
    collected(world, w, r=2)
    rnd = json.loads((w.st.path("reviews", w.rid) / "round-2.json").read_text(encoding="utf-8"))
    return [f["claim"] for f in rnd["reviewers"]["foreman"]["findings"] if f["disposition"] is None]


def ruling_kw(ruling):
    """`ruling` (`owner: <text>`, an issue comment, or `judges:p-1 recorded: <text>`, the foreman file's record) as
    `seed`'s keywords, beside round 1 posted and a second launch."""
    who, _, text = ruling.partition(": ")
    kw = dict(launches=test_foreman.TWO_LAUNCHES)
    if who == "owner":
        kw["comments"] = {2: [test_foreman.c(13, "owner", f"**Ruling:** {text}")]}
    else:
        kw.update(decisions=[{"id": "q1", "point": 1, "source": "review r round 1"}],
                  rulings=[{"decision": "q1", "ruling": text, "by": "judges:p-1", "reason": "r", "posted": "comment 13",
                            "posted_at": "2026-11-02T13:00:00Z"}])
    return kw


@pytest.mark.parametrize("path, claim", [
    ("setup.py", "changed path outside Scope paths (not ordinary source code; a fix may not touch it)"),
    ("setup.py", "changed path outside Scope paths (in U07's Scope; post the bug to the message board)"),
    ("setup.py", "changed path outside Scope paths (created or deleted; a fix modifies an existing file)"),
    ("setup.py", "changed path outside Scope paths"),
    ("src/app/billing.py", "changed path outside Scope paths (in U07's Scope; post the bug to the message board)"),
])
def test_a_reasoned_scope_finding_is_matched_by_its_prefix(world, tmp_path, monkeypatch, path, claim):
    # round 1 of U01's head review posted foreman-1-1 at `path` with `claim`, its outcome `contested: …`, no ruling yet
    # (the owner's comment below is not in the record `failing_head_rounds` reads)
    seen, contested = [], {**test_foreman.POSTED_R1, "outcome": "contested: foreman-1-1"}
    fixes = [f"{path}: pytest {FIX_TEST}::test_rounding -q — rounds half down"]
    ruled = ruling_kw("owner: foreman-1-1 finding overruled — needed")
    # the owner's `**Ruling:** foreman-1-1 finding overruled — needed` precedes round 2 on the same head, whose PR body
    # still declares `<path>: pytest tests/unit/test_fix.py::test_rounding -q — rounds half down` (test_rounding fails
    # with `path` restored and passes on the head); U07, whose Scope held src/app/billing.py unlanded in round 1, lands
    # in the saved status before round 2, so in round 2 that widened path passes both exclusions and takes the fix check
    w = fix_world(world, tmp_path, monkeypatch, fixes, base={path: BUG}, head={path: FIXED}, extra_sections=u07_section(),
                  before=round_1_posted(world, ruled, path, claim, outcome=contested["outcome"], seen=seen),
                  rounds=[contested], **ruled)
    assert seen == [0]  # failing_head_rounds(store, "U01") == 0
    owned_by(w, "U07 of this handoff, landed in the saved status")
    round_2_claims = round_2_open_claims(world, w)
    assert not any(c.startswith(("changed path outside Scope paths", f"fix: {path}")) for c in round_2_claims)


UNRELATED = "pytest tests/unit/test_fix.py::test_unrelated -q"
PASSES_RESTORED = f"fix: src/app/billing.py passes with the file restored ({UNRELATED})"  # this builder's `passes …` wording


@pytest.mark.parametrize("ruling, round_2_command, raised", [
    ("owner: foreman-1-1 allowed — the restored file still fails another way", UNRELATED, False),
    ("judges:p-1 recorded: foreman-1-1 finding overruled", UNRELATED, False),
    ("owner: foreman-1-1 allowed — the restored file still fails another way", f"{UNRELATED} -x", True),
    ("owner: foreman-1-1 finding upheld", UNRELATED, True),
])
def test_a_ruled_fix_finding_carries_by_path_kind_and_command(world, tmp_path, monkeypatch, ruling, round_2_command, raised):
    # round 1 posted foreman-1-1 `fix: src/app/billing.py passes … (pytest tests/unit/test_fix.py::test_unrelated -q)`;
    # `ruling` precedes round 2 on the same head, whose `### Fixes` declares src/app/billing.py with `round_2_command`
    kw = ruling_kw(ruling)
    w = fix_world(world, tmp_path, monkeypatch, [f"{BILLING}: {round_2_command} — rounds half down"],
                  base={BILLING: BUG}, head={BILLING: FIXED},
                  before=round_1_posted(world, kw, "fix/F1-restored.txt", PASSES_RESTORED), rounds=[test_foreman.POSTED_R1], **kw)
    round_2_claims = round_2_open_claims(world, w)
    assert any(c.startswith("fix: src/app/billing.py ") for c in round_2_claims) is raised


def test_precheck_reports_a_fix_finding_and_keeps_its_runs_output(world, tmp_path, monkeypatch):
    # `superegm precheck --unit U01 --pr-body <file>` in the builder's worktree, run twice; the PR body file declares
    # `src/app/billing.py: pytest tests/unit/test_fix.py::test_unrelated -q — rounds half down`; `collect_claims` are
    # `superegm collect`'s claims on the same head
    fixes = [f"{BILLING}: {UNRELATED} — rounds half down"]
    dod = (UNRELATED,)  # a green DoD run, whose summary (and its timing) raises nothing
    w = fix_world(world, tmp_path, monkeypatch, fixes, base={BILLING: BUG}, head={BILLING: FIXED}, dod=dod)
    builder_worktree(world, tmp_path, monkeypatch, w)
    first_exit, _, first = precheck(world, w, tmp_path, pr_body_with(fixes, dod=dod))
    first_claims = [claim for _, claim in first]
    first_run_locations = [location for location, claim in first if claim.startswith("fix: ") and location != BILLING]
    assert first_run_locations  # the restored run's output, which `passes …` names
    assert all(Path(location).is_file() for location in first_run_locations)
    precheck(world, w, tmp_path, pr_body_with(fixes, dod=dod))
    first_run_locations_after_second_precheck = first_run_locations
    monkeypatch.chdir(world.repo)
    collect_claims = [claim for _, claim in collected(world, w)[0]]
    assert first_exit == 1 and first_claims == collect_claims
    assert not any(Path(location).exists() for location in first_run_locations_after_second_precheck)


@pytest.mark.parametrize("form, carried", [("1.3.1", True), ("1.3.0", False)])
def test_the_astra_head_brief_names_the_fixes_exemption_for_a_1_3_1_body(world, tmp_path, monkeypatch, form, carried):
    # `superegm prepare` writes `r<n>/astra_brief.md` for a unit of form `form` whose head review seats astra; neither
    # its body nor its PR body says "product source"
    monkeypatch.setattr(test_foreman.foreman_mod, "runner_path", lambda: "/x/runner.py")
    body = body_131(("B1",), (FIX_DOD,)) if form == "1.3.1" else body_130(FIX_TEST, (FIX_DOD,))
    assert "product source" not in body + pr_body_with()
    w = fix_world(world, tmp_path, monkeypatch, body=body, astra={"enabled": True},
                  rounds=[test_foreman.POSTED_R1], launches=test_foreman.TWO_LAUNCHES)
    brief = (w.dir / "r2" / "astra_brief.md").read_text(encoding="utf-8")
    brief_sections = re.findall(r"^# ([^\n]+)\n\n````\n", brief, re.M)
    assert ("### Fixes" in brief and "product source" in brief) is carried
    assert brief_sections == ["Unit body", "Spec range", "Diff", "CI", "PR body", "Comments", "Amendments", "Prior round"]


@pytest.mark.parametrize("fixes, expected", [
    ([B.format("test_rounding"), B.format("test_still_red")],
     ["fix: src/app/billing.py fails on the head (pytest tests/unit/test_fix.py::test_still_red -q)"]),
    ([B.format("test_rounding")] * 5 + [B.format("test_still_red")],
     ["fix: src/app/billing.py command refused (…): pytest tests/unit/test_fix.py::test_still_red -q"]),
])
def test_each_fixes_line_of_a_repeated_path_is_checked(world, tmp_path, monkeypatch, fixes, expected):
    # astra-2-3: §5 puts each `### Fixes` command through the checks; a second line for the same path is checked as the
    # first is, and counts toward the cap of 5 lines
    w = fix_world(world, tmp_path, monkeypatch, fixes, base={BILLING: BUG}, head={BILLING: FIXED})
    fix_claims = [claim for _, claim in collected(world, w)[0] if claim.startswith("fix: ")]
    assert len(fix_claims) == len(expected)
    assert all(re.fullmatch(re.escape(e).replace("…", ".*"), c) for c, e in zip(fix_claims, expected))


PIPED = "src/a | b/setup.py"


def test_an_overruled_masked_scope_finding_stays_widened_once_its_line_is_dropped(world, tmp_path, monkeypatch):
    # astra-2-4: round 1 posted foreman-1-1 at the masked `src/a ¦ b/setup.py` (its declared fix excluded, not ordinary
    # source); the owner overruled it; round 2's PR body drops the `### Fixes` line: the path stays widened, and its
    # location is still masked, so collect records the round
    claim = f"changed path outside Scope paths ({NOT_SOURCE})"
    kw = ruling_kw("owner: foreman-1-1 finding overruled — needed")
    w = fix_world(world, tmp_path, monkeypatch, (), base={PIPED: BUG}, head={PIPED: FIXED},
                  before=round_1_posted(world, kw, "src/a ¦ b/setup.py", claim), rounds=[test_foreman.POSTED_R1], **kw)
    round_2_claims = round_2_open_claims(world, w)
    assert not any(c.startswith("changed path outside Scope paths") for c in round_2_claims)


def test_a_restored_clone_the_deadline_cuts_is_the_timed_out_finding(world, tmp_path, monkeypatch):
    # change-review-2-1: a restored clone or checkout the deadline cuts or leaves unstarted runs no restored command and is
    # `fix: <path> timed out with the file restored (<command>)`, located at the path
    from superegm import collect
    monkeypatch.setattr(collect, "bounded_git", lambda args, cwd, deadline: False)
    w = fix_world(world, tmp_path, monkeypatch, [B.format("test_rounding")], base={BILLING: BUG}, head={BILLING: FIXED})
    found = [(location, claim) for location, claim in collected(world, w)[0] if claim.startswith("fix: ")]
    assert found == [(BILLING, "fix: src/app/billing.py timed out with the file restored (pytest tests/unit/test_fix.py::test_rounding -q)")]
    assert not (w.dir / "r1" / "fix" / "F1-restored.txt").exists()


def git_in(repo, *args):
    import subprocess
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@example.invalid", "-c", "user.name=T", *args],
                   check=True, capture_output=True)


def test_bounded_git_stops_at_the_deadline(tmp_path):
    # change-review-2-1: `bounded_git` starts nothing past the deadline, and kills a checkout a slow smudge filter holds
    import time
    from superegm import collect
    assert collect.bounded_git(["init", "-q", str(tmp_path / "never")], tmp_path, time.time() - 1) is False
    assert not (tmp_path / "never").exists()
    repo = tmp_path / "repo"
    git_in(tmp_path, "init", "-q", str(repo))
    (repo / ".gitattributes").write_text("*.txt filter=slow\n", encoding="utf-8")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    git_in(repo, "add", "-A")
    git_in(repo, "commit", "-qm", "base")
    git_in(repo, "config", "filter.slow.smudge", "sleep 30; cat")
    (repo / "a.txt").unlink()
    started = time.time()
    assert collect.bounded_git(["checkout", "--", "a.txt"], repo, time.time() + 1) is False
    assert time.time() - started < 15
    assert collect.bounded_git(["--version"], repo, time.time() + 30) is True
