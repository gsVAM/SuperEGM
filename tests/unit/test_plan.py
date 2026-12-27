# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by the elephant-goldfish-model Astra fork (gsVAM), 2026.
# Modified by SuperEGM (gsVAM), 2026: U05's tests of graph, scan, decide and the plan skill; EGM's moved tests re-pointed at the spec-section-9.1 plan; U29's `width:` line, amendment 9's scan values, the split rules and the 1.2 docs sweep; the bytes case and the pins quoting 1.2's limits updated (U42); the optional-fields pins name `Corrected` (U90); README checks read the landing page and the docs pages its sections moved to; U121's `no-steps` grammar case re-pinned to the "neither form" refusal and the two-form grammar (1.3.1 design section 3.2); U122's pins of the plan docs describing the 1.3.1 unit alone, with the Step-form pins re-pinned (1.3.1 design sections 3.1 to 3.3).

"""U05's tests: `graph --plan`, `scan`, `decide`, the body parsers' Step defaults and
the `plan` skill's prose; EGM's graph/scan tests, moved here by U03, re-pointed."""

import hashlib, json, re, subprocess
from pathlib import Path
import pytest
from superegm import atomic_write, open_runcard, store
from superegm.body import MARKER_RE, fill_numbers
from superegm.graph import BODY_TEMPLATE
from superegm.scan import scan_text

from conftest import REPO, readme_text, set_config

ROOT = Path(__file__).resolve().parents[2]
FENCE = chr(96) * 3
SPEC = ("# Webhooks\n\nDelivery.\n\n## Units\n\n| Unit | Scope | Blocked by | Size |\n| --- | --- | --- | --- |\n"
        "| U01 | The queue | — | S |\n| U02 | The worker | U01 | S |\n| U03 | The admin endpoint | U02 | S |\n")
D1 = "- D1 Retry ceiling? options: (a) 5 attempts; (b) 10 attempts; owner: the owner; default: (a); blocking: no"


def section(uid, title, blocked="none", consumes=(), decide="- none", issue=None, tier=None):
  n = uid.lower()
  issue_row = f"\n| Issue | {issue} |" if issue is not None else ""
  tier_row = f"\n| Tier | {tier} |" if tier is not None else ""
  interfaces = "\n".join([f"- Consumes: {c}" for c in consumes] + [f"- Produces: {n}_fn(x: int) -> int"])
  return f"""### {uid}: {title}
| Field | Value |
| --- | --- |
| Objective | {title} exists. |
| Scope paths | `src/{n}.ts` (create), `tests/test_{n}.py` (create) |
| Design range | `docs/specs/2026-11-03-webhooks-design.md:5-10 (## Units)` |
| Blocked by | {blocked} |
| Shared files | none |
| Risk | low: new module |
| Size | S |{tier_row}{issue_row}

Interfaces
{interfaces}

Definition of done
1. The test for each Step was committed before its implementation (checked by superegm tdd-order)
2. Run `pytest tests/test_{n}.py -q` — the module's cases pass
3. Exists `src/{n}.ts`
4. CI green on the head

Review focus (this unit)
- {uid}: an empty input — returns 0; pinned by `test_{n}_empty`

Steps
1. Write the failing test `test_{n}_empty` in `tests/test_{n}.py`:
   {FENCE}python
   def test_{n}_empty(): assert {n}_fn(0) == 0
   {FENCE}
   Run `pytest tests/test_{n}.py::test_{n}_empty -q`; expected: FAIL (`NameError`).
   Implement `{n}_fn(x: int) -> int` in `src/{n}.ts`.
   Run the same command; expected: PASS. Commit `test(S1): {n} empty` then `feat(S1): {n} empty`.

Decide before build
{decide}
"""


UNITS = (section("U01", "Queue"),
         section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], D1),
         section("U03", "Admin", "U02", ["u01_fn(x: int) -> int (U01)"]))


def plan_text(spec, units=UNITS, constraints="- Python 3.11, standard library only"):
  return (f"# Handoff plan: Webhooks\n\nDesign: `{spec}`\n\n## 1. Issue template\n\n(the layout of "
          f"references/issue_template.md)\n\n## Global constraints\n{constraints}\n\n## 2. Units\n\n" + "\n".join(units))


def git(args, cwd):
  return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def store_root(world):
  return Path(json.loads((world.repo / ".superegm/config.json").read_text(encoding="utf-8"))["artifacts_dir"])


def approve(world, text=SPEC, handoff_id=None, name="2026-11-03-webhooks-design.md", append=False):
  """The spec committed and approved: a 1.1 record, or with `append` one more entry of its history (the record
  read as its first entry)."""
  spec = world.repo / "docs/specs" / name
  spec.parent.mkdir(parents=True, exist_ok=True)
  spec.write_text(text, encoding="utf-8")
  git(["add", "-A"], world.repo)
  git(["commit", "-qm", "spec"], world.repo)
  sha = hashlib.sha256(spec.read_bytes()).hexdigest()
  path = store_root(world) / "approvals" / f"{spec.stem}.json"
  path.parent.mkdir(parents=True, exist_ok=True)
  entry = {"sha256": sha, "commit": git(["rev-parse", "--short", "HEAD"], world.repo).strip(),
           "runcard": "rc-spec", "review": f"spec-{spec.stem}-c1", "approved_at": "2026-11-03T00:00:00Z",
           "voided_by": None, "handoff_id": handoff_id or f"2026-11-03-webhooks-{sha[:6]}"}
  if append:
    held = json.loads(path.read_text(encoding="utf-8"))
    entries = held.get("entries") or [{"kind": "opening", "escalated": [], **{k: v for k, v in held.items() if k not in ("path", "amended")}}]
    atomic_write(path, {"path": str(spec), "entries": entries + [{**entry, "kind": "opening", "escalated": []}]})
  else:
    atomic_write(path, {"path": str(spec), **entry, "amended": []})
  return spec, sha


def planned(world, units=UNITS, text=SPEC):
  spec, sha = approve(world, text)
  plan = world.repo.parent / "plan.md"
  plan.write_text(plan_text(spec, units), encoding="utf-8")
  return spec, sha, plan, world.open_card("plan", str(spec))


def graph(world, plan, card):
  return world.run("graph", "--plan", plan, "--runcard", card)


def find(world, name):
  return next(store_root(world).rglob(name))


def state(world):
  return json.loads(find(world, "state.json").read_text(encoding="utf-8"))  # the one handoff's, under its directory


def body_of(world, uid):
  text = find(world, f"unit_{uid}.md").read_text(encoding="utf-8")
  return re.search(r"^````markdown\n(.*?)^````$", text, re.S | re.M).group(1)


def test_graph_requires_a_matching_approval(world):
  spec, sha, plan, card = planned(world)
  spec.write_text(SPEC + "\nchanged\n", encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and "graph: no approval matches" in out and spec.name in out and "review-spec" in out
  spec.write_text(SPEC, encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 0 and f"handoff 2026-11-03-webhooks-{sha[:6]} on" in out and "wave 1: U01" in out, out
  assert state(world)["handoff_id"] == f"2026-11-03-webhooks-{sha[:6]}"
  assert f"<!-- superegm:handoff=2026-11-03-webhooks-{sha[:6]} unit=U01 spec={sha} -->" in body_of(world, "U01")


# ---------------------------------------------- EGM's tests, re-pointed at the section 9.1 plan


def test_graph_unknown_reference_cycle_and_contradiction(world):
  spec, sha, plan, card = planned(world)
  text = plan_text(spec)
  plan.write_text(text.replace("| Blocked by | U02 |", "| Blocked by | U09 |"), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and "unknown unit U09" in out
  plan.write_text(text.replace("| Blocked by | none |", "| Blocked by | U03 |"), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and "blocked-by cycle" in out and "U01" in out and "U03" in out
  plan.write_text(text.replace("| Shared files | none |", "| Shared files | `src/u01.ts`: after U02 |", 1), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and "shared-file chain contradicts the blockers" in out


def test_scan_banned_terms_mentions_and_size():
  config = {"banned_terms": ["(?i)secret-codename"], "fix_request_mention": "@copilot"}
  # The banned-term rule is not code-aware: a banned term inside a code span is
  # still refused, and the author rewords.
  assert any("banned term" in p for p in scan_text("plain `secret-codename` in code", config, "body"))
  assert any("banned term" in p for p in scan_text("the secret-codename leaks", config, "body"))
  assert any("bare mention" in p for p in scan_text("ask @alice please", config, "body"))
  assert scan_text("email a@b.example only", config, "body") == []
  assert scan_text("email a@b.example and `@alice`", config, "body") == []
  assert scan_text("@copilot\n**EGM review round 1**", config, "comment") == []
  assert any("bare mention" in p for p in scan_text("hello\n@copilot", config, "comment"))
  assert any("bare mention" in p for p in scan_text("@copilot first", config, "body"))
  big = "é" * 40_000
  assert any("split it" in p for p in scan_text(big, config, "body"))
  assert any("merge marker" in p for p in scan_text("a\n<<<<<<< HEAD\nb", config, "body"))
  assert any("missing from the body" in p for p in scan_text("x", config, "body", dod=["`npm test`"]))


def test_scan_command_over_rendered_bodies(world):
  spec, sha, plan, card = planned(world)
  text = plan_text(spec)
  plan.write_text(text.replace("Worker exists.", "Worker exists; see secret-codename."), encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  assert code == 1 and "banned term" in out and "U02" in out
  plan.write_text(text, encoding="utf-8")
  code, out = world.run("scan", "--plan", plan)
  assert code == 0 and "scan: clean" in out


CFG = {"banned_terms": ["(?i)secret-codename"], "fix_request_mention": None, "allowed_mentions": []}
B = FENCE[0]
SKIP = [
  (f"{FENCE}\nask @alice\n{FENCE}\n", []), ("~~~\nask @alice\n~~~\n", []), (f"  {FENCE}py\n  ask @alice\n  {FENCE}\n", []),
  (f"{FENCE}{B}\n{FENCE}\nask @alice\n{FENCE}\n{FENCE}{B}\n", []), (f"{FENCE}\nask @alice\n", []),
  (f"{FENCE}sh @bob{FENCE}\nask @alice\n", ["@alice"]), (f"{FENCE}a {B}\nask @alice\n", ["@alice"]),
  (f"{B}@alice{B} x\n", []), (f"{B}a{B} @alice {B}b{B}\n", ["@alice"]),
  (f"{FENCE}\nsecret-codename\n{FENCE}\n", "banned"),
]


@pytest.mark.parametrize("text, expect", SKIP)
def test_scan_text_skips_fences_and_spans(text, expect):
  import superegm
  from superegm import scan
  assert scan.scan_text.__module__ == "superegm" and not hasattr(superegm, "scan_handoff")
  problems = scan.scan_text(text, CFG, "body")
  mentions = [p.split("bare mention ")[1].split(" ")[0] for p in problems if p.startswith("mention: body:")]
  assert mentions == ([] if expect == "banned" else expect) and any("banned term" in p for p in problems) is (expect == "banned"), problems


def test_an_ordinary_body_with_a_fence_and_no_mention_passes():
  config = {"banned_terms": ["(?i)secret-codename"], "fix_request_mention": None,
            "allowed_mentions": []}
  assert scan_text("Do this:\n\n```sh\nnpm test\n```\n\nThen ship.\n", config, "body") == []
  assert scan_text("```diff\n- ```sh\n+ ```bash\n```\n", config, "comment") == []


def test_allowed_mentions_are_explicit_and_validated(world):
  config = {"banned_terms": [], "fix_request_mention": None,
            "allowed_mentions": ["@types/node"]}
  assert scan_text("import from @types/node\n", config, "body") == []
  problems = scan_text("ping @alice and @types/node\n", config, "body")
  assert [p for p in problems if "@alice" in p] and not [p for p in problems if "@types" in p]
  assert any("allowed_mentions" in p for p in problems), problems
  # R8-01: the allowlist is exact-literal over the whole token GitHub resolves.
  # `@acme` must not cover the team `@acme/release`, and `@types` must not
  # cover `@types/node`.
  team = {"banned_terms": [], "fix_request_mention": None, "allowed_mentions": ["@acme"]}
  assert any("@acme/release" in p for p in scan_text("@acme/release please look\n", team, "body"))
  bare = {"banned_terms": [], "fix_request_mention": None, "allowed_mentions": ["@types"]}
  assert any("@types/node" in p for p in scan_text("uses @types/node\n", bare, "body"))
  # the config refuses anything that is not an @name (the card is opened while it still loads)
  spec, sha, plan, card = planned(world)
  set_config(world, repo=REPO, allowed_mentions=["types"])
  code, out = graph(world, plan, card)
  assert code == 1 and "allowed_mentions must be a list of `@name` strings" in out


def test_fix_request_mention_still_passes_only_on_a_comment_first_line():
  config = {"banned_terms": [], "fix_request_mention": "@devin", "allowed_mentions": []}
  assert scan_text("@devin please fix\n", config, "comment") == []
  assert scan_text("note\n@devin please fix\n", config, "comment") != []
  assert scan_text("@devin please fix\n", config, "body") != []


def test_graph_keeps_the_handoff_id_across_a_reapproval(world):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  hid = f"2026-11-03-webhooks-{sha[:6]}"
  # comprehension-c2r5-1: a fix-design re-approval with nothing filed keeps the id though the bytes changed
  spec2, sha2 = approve(world, SPEC.replace("Delivery.", "Delivery, retried."), handoff_id=hid)
  assert sha2 != sha and graph(world, plan, card)[0] == 0
  assert state(world)["handoff_id"] == hid and f"spec={sha2} -->" in body_of(world, "U01")
  # one store, one directory per handoff (spec section 7): another spec's handoff is planned beside the open one
  spec3, sha3 = approve(world, SPEC.replace("Webhooks", "Payments"), handoff_id="2026-11-04-payments-abcdef",
                        name="2026-11-04-payments-design.md")
  plan3 = world.repo.parent / "plan3.md"
  plan3.write_text(plan_text(spec3), encoding="utf-8")
  card3 = world.open_card("plan", str(spec3))
  assert graph(world, plan3, card3)[0] == 0
  held = lambda h: json.loads((store_root(world) / h / "state.json").read_text(encoding="utf-8"))
  assert held("2026-11-04-payments-abcdef")["handoff_id"] == "2026-11-04-payments-abcdef" and held(hid)["handoff_id"] == hid


def test_graph_lists_filed_elsewhere_rows_and_refuses_a_frozen_handoff(world):
  # setup adapted to this file's helpers (ruling 6680080392): `approve` returns (spec, sha); the plan is written and its
  # card opened on the webhooks spec directly (`planned` re-approves, which would replace the history)
  spec, _ = approve(world, handoff_id="webhooks-111111")
  atomic_write(store_root(world) / "webhooks-111111/state.json", {"handoff_id": "webhooks-111111", "units": {"U01": {"number": 41}}})
  atomic_write(store_root(world) / "handoffs/webhooks-111111.json", {"id": "webhooks-111111", "spec": str(spec), "opened_at": "t", "closed_at": None})
  spec.write_text(spec.read_text(encoding="utf-8") + "| U04 | more | U03 | S |\n", encoding="utf-8")
  approve(world, text=spec.read_text(encoding="utf-8"), handoff_id="webhooks-222222", append=True)
  plan = world.repo.parent / "plan.md"
  plan.write_text(plan_text(spec), encoding="utf-8")
  card = world.open_card("plan", str(spec))
  assert "graph: U01 is filed in webhooks-111111: no section for it" in graph(world, plan, card)[1]
  plan.write_text(plan_text(spec, (section("U02", "Worker"), section("U03", "Admin", "U02"))), encoding="utf-8")
  assert graph(world, plan, card)[0] == 0 and json.loads(find(world, "handoff_units.json").read_text(encoding="utf-8"))["filed_elsewhere"] == ["U01"]
  assert "graph: webhooks-111111: not the latest approval: plan the rows in the latest handoff" in world.run("graph", "--plan", plan, "--handoff", "webhooks-111111")[1]


def test_graph_refuses_a_handoff_its_spec_never_approved(world):
  spec, _ = approve(world, handoff_id="webhooks-111111")
  plan = world.repo.parent / "plan.md"
  plan.write_text(plan_text(spec), encoding="utf-8")
  card = world.open_card("plan", str(spec))
  assert graph(world, plan, card)[0] == 0
  before = find(world, "state.json").read_text(encoding="utf-8")
  atomic_write(store_root(world) / "handoffs/other-333333.json", {"id": "other-333333", "spec": "other.md", "opened_at": "t", "closed_at": None})
  code, out = world.run("graph", "--plan", plan, "--handoff", "other-333333")
  assert code == 1 and f"graph: other-333333 is not a handoff of {spec.name}" in out
  assert "store: nosuch-999999: no such handoff" in world.run("graph", "--plan", plan, "--handoff", "nosuch-999999")[1]
  assert (store_root(world) / "webhooks-111111/state.json").read_text(encoding="utf-8") == before


def test_graph_records_the_plan_path_and_copies_the_plan(world):
  spec, sha, plan, card = planned(world)
  code, out = world.run("graph", "--runcard", card)
  assert code == 1 and "graph: no plan recorded: pass --plan on the first graph" in out
  assert graph(world, plan, card)[0] == 0
  assert state(world)["plan"] == str(plan)
  assert find(world, "handoff_plan.md").read_text(encoding="utf-8") == plan.read_text(encoding="utf-8")
  plan.write_text(plan.read_text(encoding="utf-8").replace("Worker exists.", "A worker exists."), encoding="utf-8")
  assert world.run("graph", "--runcard", card)[0] == 0
  assert "A worker exists." in find(world, "handoff_plan.md").read_text(encoding="utf-8")
  assert plan.read_text(encoding="utf-8") == plan_text(spec).replace("Worker exists.", "A worker exists.")
  assert world.run("scan", "--plan", plan)[0] == 0


FIXED_DOD_1 = "1. The test for each Step was committed before its implementation (checked by superegm tdd-order)"
GRAMMAR = [
  pytest.param("Interfaces\n- Consumes: u01_fn(x: int) -> int (U01)\n- Produces: u02_fn(x: int) -> int\n\n", "",
               "U02: expected `Interfaces`", id="no-interfaces"),
  pytest.param("- Produces: u02_fn(x: int) -> int", "- Gives: u02_fn(x: int) -> int",
               "U02: interfaces line must read `- Consumes: <name> (U<nn>)` or `- Produces: <name>`", id="interfaces-line"),
  pytest.param(FIXED_DOD_1 + "\n2. Run `pytest tests/test_u01.py -q`", "1. Run `pytest tests/test_u01.py -q`",
               "U01: definition-of-done item 1 must read `The test for each Step", id="dod-1"),
  pytest.param("3. Exists `src/u02.ts`", "3. `src/u02.ts` is documented",
               "U02: definition-of-done item 3 is not `Run `, `Exists ` or `CI green on the head`", id="dod-kind"),
  pytest.param("Review focus (this unit)\n- U02:", "- U02:", "U02: expected `Review focus (this unit)`", id="no-review-focus"),
  pytest.param("Steps\n1. Write the failing test `test_u02_empty`", "1. Write the failing test `test_u02_empty`",
               "U02: neither a `Steps` nor a `Behaviours` section", id="no-steps"),
  pytest.param("options: (a) 5 attempts; (b) 10 attempts; owner", "options: (a) 5 attempts; owner",
               "U02: decide-before-build item D1 needs two or more options", id="decide-one-option"),
  pytest.param("default: (a); blocking: no", "default: (c); blocking: no",
               "U02: decide-before-build item D1 default (c) is not one of its options", id="decide-default"),
  pytest.param(D1, "- D1 Retry ceiling? owner: the owner; default: 5; blocking: no",
               "U02: decide-before-build item must read `- D<n> <question> options: (a) <option>; (b) <option>", id="decide-egm-form"),
  pytest.param("## Global constraints\n- Python 3.11, standard library only\n\n", "",
               "no `## Global constraints` section", id="no-global-constraints"),
]


@pytest.mark.parametrize("old,new,message", GRAMMAR)
def test_graph_section_grammar(world, old, new, message):
  spec, sha, plan, card = planned(world)
  text = plan_text(spec)
  assert old in text
  plan.write_text(text.replace(old, new, 1), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and f"{plan}:" in out and message in out, out


def test_body_layout_markers_and_placeholders(world):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  body = body_of(world, "U02")
  lines = body.splitlines()
  assert MARKER_RE.match(lines[0]).groups() == (f"2026-11-03-webhooks-{sha[:6]}", "U02", sha)
  assert lines[1] == "# U02 — Worker"
  assert lines[2] == (f"Spec: `docs/specs/2026-11-03-webhooks-design.md` @ {sha[:7]} · "
                      "`docs/specs/2026-11-03-webhooks-design.md:5-10 (## Units)`")
  assert [l for l in lines if l.startswith("## ")] == [
      "## Objective", "## Interfaces", "## Definition of done", "## Global constraints",
      "## Review focus (this unit)", "## Steps", "## Decide before build", "## Scope, order and risk"]
  assert "\n- Python 3.11, standard library only\n" in body and "- [ ]" not in body
  assert "\n" + FIXED_DOD_1 + "\n2. Run `pytest tests/test_u02.py -q` — the module's cases pass\n" in body
  assert "- Consumes: u01_fn(x: int) -> int (U01)\n- Produces: u02_fn(x: int) -> int\n" in body
  assert "- U02: an empty input — returns 0; pinned by `test_u02_empty`\n" in body
  assert "1. Write the failing test `test_u02_empty` in `tests/test_u02.py`:\n   " + FENCE + "python\n" in body
  assert "\n" + D1 + "\n" in body
  assert ("Scope: `src/u02.ts` (create), `tests/test_u02.py` (create) · Blocked by: #<U01> · "
          "Shared files: none · Risk: low: new module · Size: S · Tier: doable\n") in body
  assert body.endswith(f"Branch: `superegm/2026-11-03-webhooks-{sha[:6]}/U02` · Part of #<tracking>\n")
  filled = fill_numbers(body, {"U01": 11}, tracking=10)
  assert "Blocked by: #11 ·" in filled and "Part of #10" in filled
  bodies = find(world, "handoff_bodies.md").read_text(encoding="utf-8")
  assert f"<!-- superegm:handoff=2026-11-03-webhooks-{sha[:6]} unit=tracking spec={sha} -->" in bodies
  assert "Blocked by: none ·" in body_of(world, "U01")


def test_graph_hashes_unfiled_bodies(world):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  units = json.loads(find(world, "handoff_units.json").read_text(encoding="utf-8"))
  for uid in ("U01", "U02", "U03"):
    digest = hashlib.sha256(body_of(world, uid).encode("utf-8")).hexdigest()
    assert units["units"][uid]["body_sha256"] == digest == state(world)["units"][uid]["body_sha256"]
  assert units["handoff_id"] == f"2026-11-03-webhooks-{sha[:6]}" and units["waves"] == {"1": ["U01"], "2": ["U02"], "3": ["U03"]}
  assert units["units"]["U02"]["blockers"] == ["U01"] and units["order"] == ["U01", "U02", "U03"]
  assert units["units"]["U02"]["interfaces"] == ["- Consumes: u01_fn(x: int) -> int (U01)", "- Produces: u02_fn(x: int) -> int"]
  assert units["units"]["U02"]["decisions"][0]["options"] == ["(a) 5 attempts", "(b) 10 attempts"]
  before = find(world, "handoff_units.json").read_bytes()
  assert graph(world, plan, card)[0] == 0 and find(world, "handoff_units.json").read_bytes() == before
  assert "unit_U02.md" in find(world, "unit_U02.md").name and find(world, "handoff_bodies.md").is_file()


def file_unit(world, uid, number):
  s = state(world)
  s["units"][uid]["number"] = number
  atomic_write(find(world, "state.json"), s)


def test_graph_refuses_an_edited_filed_section(world):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  file_unit(world, "U01", 7)
  filed_body, filed_hash = body_of(world, "U01"), state(world)["units"]["U01"]["body_sha256"]
  edited = plan.read_text(encoding="utf-8").replace("| Objective | Queue exists. |", "| Objective | A queue exists. |")
  edited = edited.replace("| Objective | Worker exists. |", "| Objective | A worker exists. |")
  plan.write_text(edited, encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and "graph: U01 is filed (#7) and its section differs from the stored handoff_plan.md" in out
  plan.write_text(edited.replace("| Objective | A queue exists. |", "| Objective | Queue exists. |"), encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  assert body_of(world, "U01") == filed_body and state(world)["units"]["U01"]["body_sha256"] == filed_hash
  assert "A worker exists." in body_of(world, "U02")


@pytest.mark.parametrize("item,names", [
  ("require_runcard(args, skills) -> dict", ["require_runcard"]),
  ("MARKER_RE", ["MARKER_RE"]),
  ("superegm runcard open --skill <s> --artifact <a> [--parent <id>] → <id>", ["superegm runcard open"]),
  ("superegm scan [--plan <file>] → `scan: clean`; exit 0 / 1", ["superegm scan"]),
  ("handoff_units.json key units[<id>].body_sha256", ["units[<id>].body_sha256"]),
  ("approvals/<spec-slug>.json key path, sha256, amended[], voided_by", ["path", "sha256", "amended[]", "voided_by"]),
  ("state.json key closed_at (written by U11's `close`, absent until then)", ["closed_at"]),
])
def test_interface_names(item, names):
  from superegm.scan import names_of
  assert names_of(item) == names


U02_DOD2 = "tests/test_u02.py -q` — the module's cases pass"
CLOSE = "Commit `test(S1): u02 empty` then `feat(S1): u02 empty`.\n"
SCAN = [
  pytest.param("body-size", "| Objective | Worker exists. |", "| Objective | Worker " + "x" * 49_152 + " exists. |", id="body-size"),
  pytest.param("checkbox", CLOSE, CLOSE + "   - [ ] later\n", id="checkbox"),
  pytest.param("placeholder", U02_DOD2, "tests/test_u02.py -q` — TBD", id="placeholder-tbd"),
  pytest.param("placeholder", U02_DOD2, "tests/test_u02.py -q` — handle edge cases", id="placeholder-edge"),
  pytest.param("placeholder", U02_DOD2, "tests/test_u02.py -q` — add appropriate validation", id="placeholder-validation"),
  pytest.param("placeholder", U02_DOD2, "tests/test_u02.py -q` — write tests for the above", id="placeholder-tests"),
  pytest.param("consumes-undefined", "- Consumes: u01_fn(x: int) -> int (U01)\n- Produces: u02_fn",
               "- Consumes: nothing_fn(x: int) -> int (U01)\n- Produces: u02_fn", id="consumes-undefined"),
  pytest.param("consumes-producer", "- Consumes: u01_fn(x: int) -> int (U01)\n- Produces: u02_fn",
               "- Consumes: u03_fn(x: int) -> int (U03)\n- Produces: u02_fn", id="consumes-producer"),
  pytest.param("global-constraints", "- Python 3.11, standard library only\n", "", id="global-constraints"),
  pytest.param("review-focus", "- U02: an empty input — returns 0; pinned by `test_u02_empty`\n", "", id="review-focus"),
  pytest.param("review-focus-test", "pinned by `test_u02_empty`", "pinned by `test_u02_other`", id="review-focus-test"),
  pytest.param("step-group", "   Implement `u02_fn(x: int) -> int` in `src/u02.ts`.\n", "", id="step-group"),
  pytest.param("step-scope", "`test_u02_empty` in `tests/test_u02.py`", "`test_u02_empty` in `tests/other/test_u02.py`", id="step-scope"),
  pytest.param("decision-blocking", "default: (a); blocking: no", "default: (a); blocking: yes", id="decision-blocking"),
  pytest.param("mention", "| Objective | Worker exists. |", "| Objective | Worker exists, ask @alice. |", id="mention"),
]


@pytest.mark.parametrize("rule,old,new", SCAN)
def test_scan_rules(world, rule, old, new):
  spec, sha, plan, card = planned(world)
  text = plan_text(spec)
  assert old in text
  plan.write_text(text.replace(old, new, 1), encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  assert code == 1 and f"{rule}: U02" in out and out.rstrip().endswith("problem(s)"), out
  if rule == "body-size":
    assert "exceeds 49,152: split it" in out
  plan.write_text(text, encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  assert code == 0 and out.rstrip().endswith("scan: clean"), out


D1_YES = D1.replace("blocking: no", "blocking: yes")
BLOCKED = (UNITS[0], section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], D1_YES), UNITS[2])


def test_decide_rewrites_the_plan_line_and_rerenders(world):
  spec, sha, plan, card = planned(world, BLOCKED)
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  assert code == 1 and "decision-blocking: U02" in out
  before = state(world)["units"]["U02"]["body_sha256"]
  code, out = world.run("decide", "--unit", "U02", "--decision", "D1", "--answer", "(b)", "--runcard", card)
  assert code == 0 and "recorded U02/D1 (b); re-rendered unit_U02.md" in out, out
  assert D1_YES + "; answer: (b)" in plan.read_text(encoding="utf-8")
  assert D1_YES + "; answer: (b)" in body_of(world, "U02") and state(world)["units"]["U02"]["body_sha256"] != before
  d = state(world)["decisions"]["U02/D1"]
  assert d["answer"] == "(b)" and d["by"] == "owner" and d["decided_at"] and "published" not in d
  assert not list(store_root(world).rglob("decision_comment_U02_D1.md"))
  assert world.run("scan", "--plan", plan)[0] == 0


def test_decide_refuses_an_answer_outside_the_options(world):
  spec, sha, plan, card = planned(world, BLOCKED)
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("decide", "--unit", "U02", "--decision", "D1", "--answer", "(c)", "--runcard", card)
  assert code == 1 and "decide: (c) is not an option of U02/D1" in out
  assert "answer:" not in plan.read_text(encoding="utf-8") and "decisions" not in state(world)
  code, out = world.run("decide", "--unit", "U02", "--decision", "D9", "--default", "--runcard", card)
  assert code == 1 and "decide: U02 has no decision D9" in out
  code, out = world.run("decide", "--unit", "U02", "--decision", "D1", "--default", "--judges", "judges-7", "--runcard", card)
  assert code == 0 and D1_YES + "; answer: (a)" in plan.read_text(encoding="utf-8")
  assert state(world)["decisions"]["U02/D1"]["by"] == "judges:judges-7"


def test_decide_on_a_filed_unit_leaves_the_body_as_filed(world):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  file_unit(world, "U02", 8)
  plan_before, unit_before = plan.read_bytes(), find(world, "unit_U02.md").read_bytes()
  hash_before = state(world)["units"]["U02"]["body_sha256"]
  code, out = world.run("decide", "--unit", "U02", "--decision", "D1", "--answer", "(b)", "--runcard", card)
  assert code == 0 and "recorded U02/D1 (b); post decision_comment_U02_D1.md on #8 under a github-write card" in out, out
  assert plan.read_bytes() == plan_before and find(world, "unit_U02.md").read_bytes() == unit_before
  assert state(world)["units"]["U02"]["body_sha256"] == hash_before
  comment = find(world, "decision_comment_U02_D1.md").read_text(encoding="utf-8")
  assert comment.startswith("**Decision D1:** (b) 10 attempts\n") and "Retry ceiling?" in comment
  assert state(world)["decisions"]["U02/D1"]["answer"] == "(b)"


def test_plan_skill_body_names_the_phase_2_commands():
  body = (ROOT / "skills/plan/SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
  assert len(body.encode("utf-8")) <= 24_000
  for needle in ("In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.",
                 "runcard open --skill plan --artifact", "graph --plan", "superegm scan", "decide --unit",
                 "--default", "decision-blocking", "runcard close", "/superegm:review-plan", "## Units",
                 "references/handoff_plan.md", "references/issue_template.md", "handoff_units.json", "49,152"):
    assert needle in body, needle
  ref = (ROOT / "skills/plan/references/handoff_plan.md").read_text(encoding="utf-8")
  for needle in ("Interfaces", "Behaviours", "options: (a)", "; answer: (",
                 "Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)",
                 "Global constraints", "decision_comment_"):
    assert needle in ref, needle
  template = (ROOT / "skills/plan/references/issue_template.md").read_text(encoding="utf-8")
  assert "<!-- superegm:handoff={{handoff_id}} unit={{unit_id}} spec={{spec_sha256}} -->" in template
  assert "## Scope, order and risk" in template and "#<tracking>" in template
  scenarios = (ROOT / "skills/plan/test_scenarios.yaml").read_text(encoding="utf-8")
  assert 'skill: "plan"' in scenarios and "review-plan" in scenarios


PROSE = ("skills/plan/SKILL.md", "skills/plan/references/handoff_plan.md", "skills/plan/references/issue_template.md")
CODE = ("skills/plan/scripts/superegm/graph.py", "skills/plan/scripts/superegm/scan.py", "skills/plan/scripts/superegm/decide.py")
REMOVED_PROSE = ("defer", "--published", "- [ ]", "egm:generated", "<!-- egm:handoff=", "gate --", "readiness test", "65,000",
                 "Stage 10", "egm-resolve", "docs/superpowers/plans", "handoff_state.json", "pending_approval", "fingerprint")
REMOVED_CODE = ("defer", "published", "<!-- egm:handoff=", "65_000", "handoff_state.json", "pending_approval", "fingerprint",
                "egm:generated", "require_binding")
FORMS = [(p, f) for p in PROSE for f in REMOVED_PROSE] + [(p, f) for p in CODE for f in REMOVED_CODE]


@pytest.mark.parametrize("path,form", FORMS, ids=[f"{p.rsplit('/', 1)[1]}-{f}" for p, f in FORMS])
def test_no_removed_form_in_u05_files(path, form):
  assert form not in (ROOT / path).read_text(encoding="utf-8"), f"{path} still names {form!r}"


from superegm.body import run_commands, step_paths

SHORT = ("## Definition of done\n1. The test for each Step was committed before its implementation (checked by superegm tdd-order)\n"
         "2. Run `pytest tests/unit/test_x.py -q` — all pass\n\n## Steps\n"
         f"1. Write the failing test `test_a` in `tests/unit/test_x.py`:\n   {FENCE}python\n   def test_a(): assert a() == 1\n   {FENCE}\n"
         "   Implement `a() -> int` in `src/x.py`.\n"
         f"2. Write the failing test `test_b` in `tests/unit/test_x.py`:\n   {FENCE}python\n   @pytest.mark.parametrize(\"v\", [1, 2])\n"
         f"   def test_b(v): assert b(v) == v\n   {FENCE}\n   Implement `b(v: int) -> int` in `src/x.py`.\n"
         f"3. Write the failing test `test_c` in `tests/unit/test_x.py`:\n   {FENCE}python\n   def test_c(): assert c() == 3\n   {FENCE}\n"
         "   Run `pytest tests/unit/test_x.py -k test_c -q`; expected: FAIL.\n   Implement `c() -> int` in `src/x.py`.\n"
         "   Run the same command; expected: PASS. Commit `test(S3): c` then `feat(S3): c`.\n\n## Decide before build\n- none\n")


def test_step_defaults_derived_from_the_write_line():
  assert run_commands(SHORT) == ["pytest tests/unit/test_x.py -q", "pytest tests/unit/test_x.py::test_a -q",
                                 "pytest tests/unit/test_x.py -k test_b -q", "pytest tests/unit/test_x.py -k test_c -q"]
  assert step_paths(SHORT) == [(1, "tests/unit/test_x.py", "src/x.py"), (2, "tests/unit/test_x.py", "src/x.py"), (3, "tests/unit/test_x.py", "src/x.py")]


U02_STEP_END = "   Implement `u02_fn(x: int) -> int` in `src/u02.ts`.\n   Run the same command; expected: PASS. Commit `test(S1): u02 empty` then `feat(S1): u02 empty`.\n"
MORE_STEPS = "".join(f"{n}. Write the failing test `test_u02_{n}` in `tests/test_u02.py`:\n   {FENCE}python\n   def test_u02_{n}(): assert u02_fn({n}) == {n}\n   {FENCE}\n"
                     f"   Implement the `{n}` case of `u02_fn(x: int) -> int` in `src/u02.ts`, returning its input unchanged.\n" for n in range(2, 12))
NUMBERS = [
  pytest.param(U02_STEP_END, U02_STEP_END + MORE_STEPS, "steps", "10", id="steps"),
  pytest.param("def test_u02_empty(): assert u02_fn(0) == 0", "def test_u02_empty(): assert u02_fn(0) == 0  # " + "x" * 3_000, "fenced_share", "0.40", id="fenced-share"),
]


@pytest.mark.parametrize("old,new,key,limit", NUMBERS)
def test_scan_numbers_and_warnings(world, old, new, key, limit):
  spec, sha, plan, card = planned(world)
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  numbers = json.loads(find(world, "U02.json").read_text(encoding="utf-8"))
  assert code == 0 and re.search(r"^unit\s+bytes\s+fenced_share\s+steps\s+spec_range_bytes\s+ratio", out, re.M), out
  assert set(numbers) == {"bytes", "fenced_share", "steps", "spec_range_bytes", "ratio", "warnings"} and numbers["warnings"] == []
  assert numbers["bytes"] == len(body_of(world, "U02").encode("utf-8")) and numbers["steps"] == 1
  assert numbers["spec_range_bytes"] == len("".join(SPEC.splitlines(keepends=True)[4:10]).encode("utf-8"))
  assert numbers["ratio"] == round(numbers["bytes"] / numbers["spec_range_bytes"], 2) and 0 < numbers["fenced_share"] < 0.40
  text = plan_text(spec)
  assert old in text
  plan.write_text(text.replace(old, new, 1), encoding="utf-8")
  assert graph(world, plan, card)[0] == 0
  code, out = world.run("scan", "--plan", plan)
  numbers = json.loads(find(world, "U02.json").read_text(encoding="utf-8"))
  assert code == 0 and out.rstrip().endswith("scan: clean") and numbers[key] > float(limit.replace(",", "")), out
  assert numbers["warnings"] == [f"{key} {numbers[key]:,} > {limit}"]


GOOD = ("one observable outcome", "two builders would write tests that agree", "the spec line it comes from",
        "writes no test and no implementation", "`conftest.py`", "changes what that file pins",
        "at least one `Run` item that runs the unit's own tests")
GONE = ("test(S<n>): <test name>", "pytest <test path>::<test name> -q", "pytest <test path> -k <test name> -q",
        "the test is the table")


@pytest.mark.parametrize("path,needle", [(p, n) for p in ("skills/plan/SKILL.md", "skills/plan/references/writing_plans.md") for n in GOOD])
def test_drafting_rules_in_the_plan_skill_and_writing_plans(path, needle):
  assert needle in " ".join((ROOT / path).read_text(encoding="utf-8").split()), f"{path} lacks {needle!r}"


@pytest.mark.parametrize("issue, named, message", [
  ("#7", "#7", None),
  ("#7", "#70", "graph: U02: Issue #7 is not named in the spec's `## Units` section"),
  ("7", "#7", "U02: Issue must read `#<n>`"),
])
def test_graph_parses_the_optional_issue_field_against_the_spec(world, issue, named, message):
  units = (UNITS[0], section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], D1, issue=issue), UNITS[2])
  spec, sha, plan, card = planned(world, units, SPEC.replace("The worker |", f"The worker, adopting {named} |"))
  code, out = graph(world, plan, card)
  if message:
    assert code == 1 and message in out, out
    return
  assert code == 0, out
  parsed = json.loads(find(world, "handoff_units.json").read_text(encoding="utf-8"))["units"]
  assert parsed["U02"]["issue"] == 7 and parsed["U01"]["issue"] is None
  assert "| Issue |" not in body_of(world, "U02") and "#7" not in body_of(world, "U02")
  assert "Issue" not in world.ns["FIELDS"] and world.ns["OPTIONAL_FIELDS"] == ("Issue", "Tier", "Corrected")


@pytest.mark.parametrize("tier, message", [(None, None), ("difficult", None), ("easy", None), ("hard", "U02: tier must be difficult, doable or easy")])
def test_graph_parses_the_optional_tier_field_into_the_units_and_the_body(world, tier, message):
  units = (UNITS[0], section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], D1, tier=tier), UNITS[2])
  spec, sha, plan, card = planned(world, units)
  code, out = graph(world, plan, card)
  if message:
    assert code == 1 and f"{plan}:" in out and message in out, out
    return
  assert code == 0, out
  parsed = json.loads(find(world, "handoff_units.json").read_text(encoding="utf-8"))["units"]
  assert parsed["U02"]["tier"] == (tier or "doable") and parsed["U01"]["tier"] == "doable"
  assert f"· Risk: low: new module · Size: S · Tier: {tier or 'doable'}\n" in body_of(world, "U02")
  assert world.ns["OPTIONAL_FIELDS"] == ("Issue", "Tier", "Corrected") and world.ns["TIERS"] == ("difficult", "doable", "easy")
  (world.repo / ".superegm/body.md").write_text(BODY_TEMPLATE.replace(" · Tier: {{tier}}", ""), encoding="utf-8")
  set_config(world, repo=REPO, issue_template=".superegm/body.md")
  code, out = graph(world, plan, card)
  assert code == 1 and "issue template lacks {{tier}}" in out, out


PAIR, CLAIM = "spec-2026-11-03-webhooks-design-c1:design-1-2", "the cap is unstated"
D_ESC = f"- D2 {PAIR}: {CLAIM} options: (a) cap at 5; (b) cap at 8; owner: the owner; default: (a); blocking: yes"
MSG = f"graph: {PAIR} needs a `## Units` row or a `blocking: yes` D<n> line naming it with the finding's claim verbatim"


def escalated(world, decide, text=SPEC):
  """U02 planned with `decide`, the approval carrying `escalated: [PAIR]`, the finding seeded in its round file."""
  units = (UNITS[0], section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], decide), UNITS[2])
  spec, sha, plan, card = planned(world, units, text)
  path = store_root(world) / "approvals" / f"{spec.stem}.json"
  atomic_write(path, json.loads(path.read_text(encoding="utf-8")) | {"escalated": [PAIR]})
  rid, fid = PAIR.split(":")
  finding = {"id": fid, "severity": "high", "location": "§1", "regression": "no", "claim": CLAIM, "disposition": "escalated", "ruling": None}
  atomic_write(store_root(world) / "reviews" / rid / "round-1.json", {"round": 1, "reviewers": {"design": {"findings": [finding]}}})
  return plan, card


@pytest.mark.parametrize("decide, text, message", [
  (D_ESC, SPEC, None), (D1, SPEC + f"Escalated: {PAIR} is U02's.\n", None),
  (D_ESC.replace("blocking: yes", "blocking: no"), SPEC, MSG), (D_ESC.replace(CLAIM, "the cap"), SPEC, MSG), (D1, SPEC, MSG),
])
def test_graph_requires_a_units_row_or_a_blocking_decision_per_escalated_pair(world, decide, text, message):
  plan, card = escalated(world, decide, text)
  code, out = graph(world, plan, card)
  assert code == (1 if message else 0) and (message or "wrote handoff_plan.md") in out, out


def test_scan_requires_the_judges_on_an_escalated_decision_in_leavemealone_mode(world):
  set_config(world, repo=REPO, mode="leavemealone")
  plan, card = escalated(world, D_ESC)
  assert graph(world, plan, card)[0] == 0
  assert world.run("decide", "--unit", "U02", "--decision", "D2", "--default", "--runcard", card)[0] == 0
  assert "decision-ruler: U02: D2 answered by owner in leavemealone-mode: decide --judges <panel>" in world.run("scan", "--plan", plan)[1]
  assert world.run("decide", "--unit", "U02", "--decision", "D2", "--default", "--judges", "q-1", "--runcard", card)[0] == 0
  assert world.run("scan", "--plan", plan)[0] == 0


LOOP, SPEC_SKILL, HC = "skills/review-spec/references/review_loop.md", "skills/review-spec/SKILL.md", "skills/plan/references/handoff_config.md"
U16_PROSE = [
  (LOOP, "equals the artifact's current bytes (a head has no byte test)"),
  (LOOP, "`fixed: re-review on the current bytes`"),
  (LOOP, "fixed needs changed bytes"),
  (LOOP, "a spec edited after the approval that names it"),
  (SPEC_SKILL, "`accept the remainder` (not while the reviewed bytes moved)"),
  (SPEC_SKILL, "`stop` alone, ruled with no `--owner` or `--judges`"),
  (SPEC_SKILL, "escalated finding(s) await the owner"),
  ("skills/review-plan/SKILL.md", "review open --kind plan --artifact '<unit>' --reviewers '<panel>' --runcard '<card>'"),
  ("skills/judges/SKILL.md", "the reply's `saw:` line, first or last"),
  (HC, '"commit_trailer": "",'),
  (HC, "inside a fenced code block or an inline code span is never a mention"),
]


@pytest.mark.parametrize("path, needle", U16_PROSE)
def test_convergence_cap_saw_and_trailer_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), f"{path} lacks {needle!r}"


PROSE_ROWS = [
  ("skills/plan/SKILL.md", "A row the section's `Landed:` line names (a unit that landed in an earlier handoff) gets no section."),
  ("skills/review-plan/SKILL.md", "a row the section's `Landed:` line names counts as covered"),
  ("skills/plan/references/handoff_plan.md", "| Issue | Optional; `#<n>`, an open issue in `config.repo` that `file` adopts instead of creating one"),
  ("skills/plan/references/handoff_plan.md", "`graph` refuses a `#<n>` the spec's `## Units` section does not name"),
  ("skills/plan/references/handoff_plan.md", "the dry run heads such a unit `### edit #<n> <unit> (old body sha256 <hex>)` where a created unit reads `### issue <unit>`"),
  ("skills/file/SKILL.md", "A unit whose section carries `Issue: #<n>` is adopted, not created"),
  ("skills/file/SKILL.md", "### edit #<n> <unit> (old body sha256 <hex>)"),
  ("skills/file/SKILL.md", "`adopt: #<n> body changed since the dry run`"),
  ("skills/file/SKILL.md", "and, per adopted issue, four more (the issue, its parent, its dependencies, its comments)"),
]


@pytest.mark.parametrize("path, needle", PROSE_ROWS)
def test_landed_rows_and_the_issue_field_in_the_plan_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), f"{path} lacks {needle!r}"


TIER_PROSE = [
  ("skills/plan/references/handoff_plan.md", "| Tier | doable |"),
  ("skills/plan/references/handoff_plan.md", "| Tier | Optional; `difficult`, `doable` or `easy`, set by the author"),
  ("skills/plan/references/handoff_plan.md", "`difficult` when the unit holds a novel algorithm or an unverified platform behaviour, or it consumes the interfaces of more than one subsystem"),
  ("skills/plan/references/handoff_plan.md", "`easy` when every behaviour is mechanical (a renamed output, a new refusal line, a constant); else `doable`"),
  ("skills/plan/references/handoff_plan.md", "a section without it is doable; another word is refused as a bad `Size` is"),
  ("skills/plan/references/handoff_plan.md", "picks the builder's model and effort (`builder.tiers`; doable is `builder.model` and `builder.effort`)"),
  ("skills/plan/references/issue_template.md", "· Size: {{size}} · Tier: {{tier}}"),
  ("skills/plan/references/issue_template.md", "| `{{tier}}` | The unit's tier, `doable` when the section has no `Tier:` row. |"),
  ("skills/plan/references/issue_template.md", "A repository `issue_template` written before 1.2 lacks `{{tier}}`: its next `graph --plan` refuses it with `issue template lacks {{tier}}` until the line gains one"),
  ("skills/plan/SKILL.md", "Set `Tier:` on every section"),
  ("skills/plan/SKILL.md", "a wrong tier costs rounds")]


@pytest.mark.parametrize("path, needle", TIER_PROSE)
def test_the_tier_field_in_the_plan_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), (path, needle)


def test_every_scan_call_in_the_plan_skills_names_the_plan():
  """`scan` takes no card and no spec: without `--plan` a 1.2 store resolves no handoff (change-review-1-2)."""
  for path in ("skills/plan/SKILL.md", "skills/review-plan/SKILL.md"):
    calls = re.findall(r"'<HELPER>' scan [^`]*", (ROOT / path).read_text(encoding="utf-8"))
    assert calls and all(call.startswith("'<HELPER>' scan --plan ") for call in calls), (path, calls)


from superegm.graph import width_line

@pytest.mark.parametrize("shared, line", [
  ({}, "width: none"),
  ({"U02": "`src/u01.ts`: after U01"}, "width: none"),
  ({"U02": "`src/u01.ts`: after U01", "U03": "`src/u01.ts`: after U02"}, "width: chains src/u01.ts: U01 > U02 > U03 (after U02)"),
  ({"U01": "`src/u01.ts`: before U02, before U03"}, "width: none"),
  ({"U02": "`src/u01.ts`: after U01; `src/u02.ts`: before U03", "U03": "`src/u01.ts`: after U02"}, "width: chains src/u01.ts: U01 > U02 > U03 (after U02)"),
  ({"U02": "`src/u01.ts`: after U01; `src/u02.ts`: after U01", "U03": "`src/u01.ts`: after U02; `src/u02.ts`: after U02"},
   "width: chains src/u01.ts: U01 > U02 > U03 (after U02); src/u02.ts: U01 > U02 > U03 (after U02)")])
def test_graph_prints_the_width_line_after_the_waves(world, shared, line):
  units = tuple(s.replace("| Shared files | none |", f"| Shared files | {shared.get(u, 'none')} |") for u, s in zip(("U01", "U02", "U03"), UNITS))
  spec, sha, plan, card = planned(world, units)
  code, out = graph(world, plan, card)
  assert code == 0 and out.index("wave 3: U03\n") < out.index(line + "\n") < out.index("critical path:"), out
  assert width_line(json.loads(find(world, "handoff_units.json").read_text(encoding="utf-8"))) == line
  chain = lambda *edges: {"units": {u: {"shared": [{"path": "x.py", "order": [{"kind": "after", "unit": p}]}] if p else []} for u, p in edges}}
  assert width_line(chain(("U01", None), ("U02", "U01"), ("U03", "U02"), ("U04", "U03"))) == "width: chains x.py: U01 > U02 > U03 > U04 (after U02)"
  assert width_line(chain(("U01", None), ("U02", "U01"), ("U03", "U02"), ("U04", "U02"))) == "width: chains x.py: U01 > U02 > U03 (after U02); x.py: U01 > U02 > U04 (after U02)"


PLAN_SKILL, PLAN_REF, TEMPLATE = PROSE
SPLIT = [
  (PLAN_SKILL, "A unit's Scope stays within one subsystem", True), (PLAN_SKILL, "written as two units", True),
  (PLAN_SKILL, "one closing unit per release", True), (PLAN_SKILL, "`docs: see U<n>`", True), (PLAN_SKILL, "`test_helper.py`", True),
  (PLAN_SKILL, "Size `L` is a split candidate", True), (PLAN_SKILL, "Read the `width:` line before `scan`", True),
  (PLAN_SKILL, "wave plan", True), (PLAN_SKILL, "singleton", True), (PLAN_SKILL, "`approve-spec --amend-units`", True),
  (PLAN_REF, "which the per-unit check reports as a split candidate", True), (PLAN_REF, "about twenty Step groups", False),
  (PLAN_REF, "`width: none`", True), (PLAN_REF, "(after U<b>)", True), (PLAN_REF, "Waves:", True),
  (TEMPLATE, "24,576", False), (TEMPLATE, "ten behaviours or a fenced share of 0.40", True), (TEMPLATE, "32,768", False), (TEMPLATE, "twenty Steps", False),
]


@pytest.mark.parametrize("path, needle, present", SPLIT, ids=[f"{p.rsplit('/', 1)[1]}:{n[:30]}" for p, n, _ in SPLIT])
def test_the_split_rules_in_the_plan_skill_and_its_references(path, needle, present):
  assert (needle in (ROOT / path).read_text(encoding="utf-8")) is present, (path, needle)


DOCS = [("docs/claude.md", n, True) for n in (
          "SUPEREGM_ROLE=driver", "AbandonProcessGroup", "`~/.superegm/env`", "`~/.superegm/registry.json`", "`~/.superegm/notify`",
          "--plugin-dir", "--strict-mcp-config", "ENABLE_CLAUDEAI_MCP_SERVERS=false", "disableClaudeAiConnectors",
          "`--effort <level>`", "CLAUDE_CODE_EFFORT_LEVEL", "`driver/<handoff>.json`", "`launches/<unit>_r<n>_plugins.json`",
          "`launches/<unit>_r<n>_mcp.json`", "references/claude-code-tools.md", "accepted before the cap", "`acceptable:`",
          "`decision open --point 5`")] + \
       [("README.md", n, True) for n in (
          "ingested as findings", "`**Ruling:**`", "`/superegm:inbox`", "`~/.superegm/notify`", "`/superegm:driver`",
          "superegm driver install", "`~/.superegm/env`", "superegm register", "caffeinate", "re-runs every DoD `Run` item",
          "test delta", "`review ingest --pr`", "`config.builder.plugins`", "`config.builder.mcp`", "`launches/<unit>_r<n>_plugins.json`",
          "`builder.effort`", "<!-- superegm:board -->", "`builder.stall_minutes`", "closes the tracking issue", "`Tier:`",
          "`builder.tiers`", "`--team`", "accepted before the cap", "`acceptable:`", "`decision open --point 5`")] + \
       [("README.md", "_managed.json", False)]


@pytest.mark.parametrize("path, needle, present", DOCS, ids=[f"{Path(p).name}:{n[:30]}" for p, n, _ in DOCS])
def test_the_1_2_docs_sweep(path, needle, present):
  text = readme_text() if path == "README.md" else (ROOT / path).read_text(encoding="utf-8")
  assert (needle in text) is present, (path, needle)


ITEM_1_130 = "The test for each Step was committed before its implementation (checked by superegm tdd-order)"
ITEM_1_131 = "Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)"
BEHAVIOUR_SECTION = "Behaviours\n- B1: an empty input — returns 0 (§3.2)\n"


def u02_of(kind):
  """U02's plan section of `kind`: its pieces are `head` (to the Definition of done), `focus_steps` and `tail` (Decide before build on)."""
  text = section("U02", "Worker", "U01", ["u01_fn(x: int) -> int (U01)"], D1)
  head, rest = text.split("Review focus (this unit)\n", 1)
  focus_steps, tail = ("Review focus (this unit)\n" + rest).split("Decide before build\n", 1)
  tail = "Decide before build\n" + tail
  focus = focus_steps.split("Steps\n1.", 1)[0]  # the Review focus section alone
  return {
    "a Steps section and a Behaviours section": head + focus_steps + BEHAVIOUR_SECTION + "\n" + tail,
    "a Behaviours section and a Steps section": head.replace(ITEM_1_130, ITEM_1_131) + BEHAVIOUR_SECTION + "\n" + focus_steps + tail,
    "a Review focus section and a Behaviours section": head.replace(ITEM_1_130, ITEM_1_131) + focus + BEHAVIOUR_SECTION + "\n" + tail,
    "a Behaviours section and a Review focus section": head.replace(ITEM_1_130, ITEM_1_131) + BEHAVIOUR_SECTION + "\n" + focus + tail,
    "a Behaviours section after the decisions of a Steps unit": head + focus_steps + tail + "\n" + BEHAVIOUR_SECTION,
    "a Steps section after the decisions of a Behaviours unit": head.replace(ITEM_1_130, ITEM_1_131) + BEHAVIOUR_SECTION + "\n" + tail + "\n" + focus_steps,
    "neither a Steps nor a Behaviours section": head + tail,
    "a Behaviours section and 1.3's item 1": head + BEHAVIOUR_SECTION + "\n" + tail,
    "a Steps section and §3.1's item 1": head.replace(ITEM_1_130, ITEM_1_131) + focus_steps + tail,
  }[kind]


@pytest.mark.parametrize("u02, message", [
  ("a Steps section and a Behaviours section", "U02: a `Steps` section and a `Behaviours` section"),
  ("a Behaviours section and a Steps section", "U02: a `Steps` section and a `Behaviours` section"),
  ("a Review focus section and a Behaviours section", "U02: a `Review focus (this unit)` section and a `Behaviours` section"),  # no Steps to name
  ("a Behaviours section and a Review focus section", "U02: a `Review focus (this unit)` section and a `Behaviours` section"),
  ("a Behaviours section after the decisions of a Steps unit", "U02: a `Steps` section and a `Behaviours` section"),
  ("a Steps section after the decisions of a Behaviours unit", "U02: a `Steps` section and a `Behaviours` section"),
  ("neither a Steps nor a Behaviours section", "U02: neither a `Steps` nor a `Behaviours` section"),
  ("a Behaviours section and 1.3's item 1", ITEM_1_131),
  ("a Steps section and §3.1's item 1", ITEM_1_130),
])
def test_graph_refuses_a_unit_of_both_forms_or_neither(world, u02, message):
  # U02's section holds `u02`; graph exits 1 with the plan path, the unit id and, for item 1, the fixed text of the unit's own form
  spec, sha, plan, card = planned(world)
  plan.write_text(plan_text(spec, (UNITS[0], u02_of(u02), UNITS[2])), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 1 and f"{plan}:" in out and "U02" in out and message in out, out


def test_graph_reads_a_section_heading_outside_a_fence_only(world):
  # a fenced test fixture holding a standalone `Behaviours` line is Steps text, as in 1.3: the unit stays 1.3.0 and graphs
  spec, sha, plan, card = planned(world)
  units = tuple(u.replace(f"   def test_u0{n}_empty():", f"   FIXTURE = '''\nBehaviours\n'''\n   def test_u0{n}_empty():") for n, u in enumerate(UNITS, 1))
  assert all("\nBehaviours\n" in u for u in units)
  plan.write_text(plan_text(spec, units), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 0, out
  assert "\nBehaviours\n" in body_of(world, "U02") and "## Behaviours" not in body_of(world, "U02")


def test_graph_keeps_a_fence_open_past_a_fence_line_with_an_info_string(world):
  # inside a fenced test, a fixture line "```markdown" opens no fence and closes none (it carries an info string), so the
  # `Behaviours` line after it is still Steps text, as in 1.3: the unit stays 1.3.0 and graphs
  spec, sha, plan, card = planned(world)
  units = tuple(u.replace(f"   def test_u0{n}_empty():", f"   FIXTURE = '''\n   ```markdown\n   Behaviours\n   '''\n   def test_u0{n}_empty():")
                for n, u in enumerate(UNITS, 1))
  assert all("\n   ```markdown\n   Behaviours\n" in u for u in units)
  plan.write_text(plan_text(spec, units), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 0, out
  assert "\n   Behaviours\n" in body_of(world, "U02") and "## Behaviours" not in body_of(world, "U02")


from superegm.body import form as body_form


@pytest.mark.parametrize("indented, form", [("Steps", "1.3.0"), ("Review focus (this unit)", "1.3.0"), ("Behaviours", "1.3.1")])
def test_graph_reads_an_indented_section_heading(world, indented, form):
  # a heading line with leading whitespace is the heading, as `_heading` read it in 1.3: the unit graphs in its own form
  spec, sha, plan, card = planned(world)
  if form == "1.3.0":
    u02 = u02_of("a Steps section and §3.1's item 1").replace(ITEM_1_131, ITEM_1_130)
  else:
    u02 = u02_of("a Behaviours section and 1.3's item 1").replace(ITEM_1_130, ITEM_1_131)
  u02 = u02.replace(f"\n{indented}\n", f"\n  {indented}\n", 1)
  assert f"\n  {indented}\n" in u02
  plan.write_text(plan_text(spec, (UNITS[0], u02, UNITS[2])), encoding="utf-8")
  code, out = graph(world, plan, card)
  assert code == 0, out
  assert body_form(body_of(world, "U02")) == form


@pytest.mark.parametrize("needle, present", [
  ("Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)", True),
  ("- B<n>: <input or situation> — <expected outcome> (§<spec section>)", True),
  ("- none: <reason>", True),
  ("numbered from B1 with no gap", True),
  ("the unit's Steps", False),
  ("the Steps leave a design choice open", False),
  ("Review focus (this unit)", False),
  ("checked by superegm tdd-order", False),
  ("Write the failing test", False),
  ("test(S<n>)", False),
])
def test_handoff_plan_describes_the_1_3_1_unit(needle, present):
  # §3.1: handoff_plan.md describes the 1.3.1 unit alone
  text = " ".join((ROOT / "skills/plan/references/handoff_plan.md").read_text(encoding="utf-8").split())
  assert (needle in text) is present, needle


@pytest.mark.parametrize("path", ["skills/plan/SKILL.md", "skills/plan/references/writing_plans.md",
                                  "skills/plan/references/handoff_plan.md"])
def test_plan_docs_say_what_a_good_behaviour_is(path):
  # §3.3: a good behaviour, no test or implementation in a plan, the Scope's test files; no Step form left
  text = " ".join((ROOT / path).read_text(encoding="utf-8").split())
  assert all(n in text for n in GOOD), path
  assert not any(n in text for n in GONE), path


from superegm.graph import BODY_TEMPLATE_BEHAVIOURS


def test_issue_template_shows_the_behaviours_layout():
  # §3.2: the default layout is BODY_TEMPLATE_BEHAVIOURS
  raw = (ROOT / "skills/plan/references/issue_template.md").read_text(encoding="utf-8")
  text = " ".join(raw.split())
  layout = raw.split("## Default layout", 1)[1].split("## Placeholders", 1)[0]
  assert BODY_TEMPLATE_BEHAVIOURS.strip() in layout
  assert "{{steps}}" not in layout and "{{review_focus}}" not in layout
  assert "| `{{behaviours}}` |" in raw and "must hold `{{behaviours}}`" in text
  assert "ten behaviours or a fenced share of 0.40" in text and "every review-focus test in its unit's Steps" not in text


@pytest.mark.parametrize("path, needle", [
  ("skills/plan/references/issue_template.md", "for a unit with a `B<n>` line, a `Run` item in its definition of done and a test file in its Scope"),
  ("skills/plan/references/handoff_plan.md", "more than one `none` line"),
  ("skills/plan/references/handoff_plan.md", "a Scope path reads as a file when its last segment holds a `.`, and as a directory otherwise"),
  ("skills/plan/references/handoff_plan.md", "may start with the segment heads of any of the unit's DoD `Run` items"),
  ("skills/plan/SKILL.md", "`form` (a body that reads as another form than its unit's"),
  ("skills/plan/references/writing_plans.md", "a `Decide before build` item"),
])
def test_plan_docs_state_the_scan_rules_a_behaviour_unit_meets(path, needle):
  # §3.1, §3.2: scan's `behaviour` and `form` rules as scan.py applies them, and the DoD row's last sentence
  assert needle in " ".join((ROOT / path).read_text(encoding="utf-8").split()), (path, needle)
