# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U11's tests: `judges question`, the leavemealone routing, `close`, the; README checks read the landing page and the docs pages its sections moved to.
# integrate skill, the docs, the README and the removed-mechanism sweep; the `blocked-launch` and `blocked-closed`
# forms read the pending point-3 decision (U31); `close` closes a merged unit's open issue and the tracking issue, `--note` (U32).
# Modified by SuperEGM (gsVAM), 2026: a head's recorded sha is a full 40-hex commit sha (U101's recovering a round, 1.3 design section 3.4); U118's doc tests: the README's 1.3 rebase, the 1.3 facts, the #255 rows, the docs the 1.3 siblings defer, the data notices' `# Amendments`, the config reference and the head cap, read from each document's body and not its provenance comment (1.3 design section 7); U131's doc tests: the invariants, the workflow page and the pages that name the builder contract, read from each page's own body (1.3.1 design sections 3.1, 4 to 6, 8).

"""U11: leavemealone routing and finish (design sections 12, 13.2 and 15)."""

import json
import re
from pathlib import Path

import pytest

from conftest import README_PAGES, REPO, readme_text
from superegm import atomic_write, store

ROOT = Path(__file__).resolve().parents[2]
HEAD = "a" * 40  # a head's sha: the full 40-hex commit sha (U101)
FINDING = "change-review-1-1 | high | src/x.py:3 | regression: no | the retry loop never backs off"
LOW = "change-review-1-2 | low | src/x.py:9 | regression: no | a stray print"
CI = "foreman-1-1 | high | ci | regression: no | CI not green on this head"
INTERFACE_COMMENT = ("**Deviation (interface):** `deliver(job)` needs a `retries` argument\n"
                     "**Builder status:** BLOCKED\n- (a) add `retries: int = 5` to `deliver`\n"
                     "- (b) read the ceiling from config\n")


def put(world, obj, *key):
  path = store(world.repo).path(*key)
  if isinstance(obj, str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj, encoding="utf-8")
  else:
    atomic_write(path, obj)
  return path


def seed(world):
  """One handoff: U07 filed as #410, U08 (#412) consumes a U07 name, U09 (#415) does not."""
  put(world, {"handoff_id": "sample-design-abc123",
              "design": {"path": str(world.spec.resolve())},  # require_runcard matches a --unit call against it
              "units": {"U07": {"number": 410}, "U08": {"number": 412}, "U09": {"number": 415}}}, "state")
  put(world, {"units": {"U07": {"decisions": [{"id": "D1", "question": "Retry ceiling?", "owner": "gsVAM",
                                                "options": ["(a) 5 attempts", "(b) 10 attempts"],
                                                "default": "a", "blocking": True}]}}}, "units")
  put(world, "### U08: Admin\n\n## Interfaces\n- Consumes: deliver (U07)\n", "unit", "U08")
  put(world, "### U09: Queue\n\n## Interfaces\n- Consumes: enqueue (U01)\n", "unit", "U09")


ISSUES = {"U07": (410, 510), "U08": (412, 512), "U09": (415, 515)}   # unit: (issue, PR); the tracking issue is #400


def closable(world, saved, before):
  """`seed`, the tracking issue #400, each unit's saved fingerprint (`landed`, `merged`: a PR merged since, `open`:
  a PR not merged, `none`: no PR) and its issue's state on GitHub; `gh issue close` and `gh api .../pulls/<n>` served."""
  seed(world)
  state = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))
  state["tracking"] = {"number": 400}
  state["status"] = {"units": {u: {"landed": w == "landed", "pr": None if w == "none" else ISSUES[u][1]} for u, w in saved.items()}}
  put(world, state, "state")
  for n, st in zip([400, *(i for i, _ in ISSUES.values())], ("open", *before)):
    world.gh.issues[n] = {"number": n, "state": st, "labels": []}
  merged = {ISSUES[u][1]: w == "merged" for u, w in saved.items()}

  def issue(args, cwd, token=None):
    if args[1] != "close":
      return world.gh.do_issue(args)
    assert args[3:] == ["--reason", "completed", "-R", REPO], args
    world.gh.issues[int(args[2])]["state"] = "closed"
    return world.gh.ok(text="")

  def api(args, cwd, token=None):
    match = re.fullmatch(rf"repos/{REPO}/pulls/(\d+)", world.gh.endpoint_of(args))
    return world.gh.ok({"merged": merged[int(match.group(1))]}) if match else world.gh.do_api(args)
  world.gh.extend("issue", issue); world.gh.extend("api", api)


def comment(world, cid, body):
  """A builder comment served at `gh api repos/<repo>/issues/comments/<id>`; every other route stays `do_api`'s."""
  world.gh.comments[cid] = {"id": cid, "user": {"login": "builder-bot"}, "body": body}

  def api(args, cwd, token=None):
    match = re.fullmatch(rf"repos/{REPO}/issues/comments/(\d+)", world.gh.endpoint_of(args))
    return world.gh.ok(world.gh.comments[int(match.group(1))]) if match else world.gh.do_api(args)
  world.gh.extend("api", api)


def record(world, review, reviewer, lines, runcard, tmp_path):
  path = tmp_path / f"{reviewer}.txt"
  path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
  code, out = world.run("review", "record", "--review", review, "--round", "1", "--sha256", HEAD,
                        "--reviewer", reviewer, "--findings", str(path), "--isolation", "clean",
                        "--model", "inherit:opus", "--effort", "max:max", "--runcard", runcard)
  assert code == 0, out


def head_review(world, runcard, tmp_path, findings=(FINDING, LOW)):
  code, out = world.run("review", "open", "--kind", "head", "--artifact", "U07", "--sha256", HEAD,
                        "--reviewers", "change-review", "--runcard", runcard)
  assert code == 0, out
  review = out.strip()
  # A head's rounds are the unit's `rounds[]` entries (U04): `review record` needs round 1's.
  put(world, {"dispatch_id": "d1", "decisions": [], "rulings": [],
              "rounds": [{"round": 1, "runcard": runcard, "launch": 1, "head": HEAD, "phase": "collected",
                          "dispatch_id": "d1", "outcome": None, "posted_at": None}]}, "foreman", "U07")
  record(world, review, "change-review", list(findings), runcard, tmp_path)
  record(world, review, "foreman", [CI], runcard, tmp_path)
  return review


@pytest.mark.parametrize("form", ["round", "cap", "cap-spent", "decision", "blocked-comment", "blocked-launch", "blocked-closed"])
def test_judges_question_forms(world, tmp_path, form):
  seed(world)
  runcard = world.card("wave")
  review = head_review(world, runcard, tmp_path)
  if form == "cap-spent":
    path = store(world.repo).path("reviews", review, "review.json")
    spent = json.loads(path.read_text(encoding="utf-8"))
    spent["rulings"].append({"id": "R1", "ruling": "continue", "by": "owner", "at": "t"})
    put(world, spent, "reviews", review, "review.json")
  comment(world, 123, INTERFACE_COMMENT)
  put(world, {"launches": [{"round": 1, "status": "exited 0"}]}, "launches", "U07")
  if form in ("blocked-launch", "blocked-closed"):  # the pending point-3 decision the form renders (U31)
    f = json.loads(store(world.repo).path("foreman", "U07").read_text(encoding="utf-8"))
    f["decisions"].append({"id": "q1", "point": 3, "source": "launch 1" if form == "blocked-launch" else "closed 41",
                           "options": ["relaunch", "stop the unit"]})
    put(world, f, "foreman", "U07")
  args, expected = {
      "round": (["--review", review, "--round", "1", "--reason", "change-review-1-1=the test covers it"],
                "## Q1 change-review-1-1 (high, src/x.py:3): the retry loop never backs off\n"
                "- (a) finding upheld\n- (b) finding overruled — the test covers it\n- (c) redesign — the retry loop never backs off\n"),
      "cap": (["--review", review, "--cap"], f"## Q1 {review} is at its cap\n- (a) one more round\n- (b) stop\n"
              "- (c) redesign — the head is at its cap after 1 rounds: the retry loop never backs off\n"),
      "cap-spent": (["--review", review, "--cap"], f"## Q1 {review} is at its cap\n- (a) stop\n"
                    "- (b) redesign — the head is at its cap after 1 rounds: the retry loop never backs off\n"),
      "decision": (["--unit", "U07", "--decision", "D1"],
                   "## Q1 U07 D1: Retry ceiling?\n- (a) 5 attempts\n- (b) 10 attempts\n"),
      "blocked-comment": (["--unit", "U07", "--blocked", "123"],
                          "## Q1 U07 BLOCKED (comment 123): **Deviation (interface):** `deliver(job)` needs a `retries` argument\n"
                          "- (a) add `retries: int = 5` to `deliver`\n- (b) read the ceiling from config\n- (c) stop the unit\n"),
      "blocked-launch": (["--unit", "U07", "--blocked", "launch", "1"],
                         "## Q1 U07 launch 1 (exited 0) ended with no pull request\n- (a) relaunch\n- (b) stop the unit\n"),
      "blocked-closed": (["--unit", "U07", "--blocked", "closed", "41"],
                         "## Q1 U07: #41 was closed by the builder account\n- (a) relaunch\n- (b) stop the unit\n"),
  }[form]
  code, out = world.run("judges", "question", *args, "--runcard", runcard)
  assert code == 0, out
  path = Path(out.splitlines()[0])
  assert path.is_file() and path.read_text(encoding="utf-8") == expected
  assert f"question rendered: {path}" in (world.artifacts / "journal.md").read_text(encoding="utf-8")
  code, out = world.run("judges", "open", "--question", str(path), "--evidence", str(world.spec), "--parent", runcard)
  assert code == 0, out
  code, out = world.run("judges", "question", *args, card=None)
  assert code == 1 and "runcard: --runcard is required" in out, out


def test_a_cap_redesign_with_no_unsettled_claim_names_the_rounds_alone(world, tmp_path):
  seed(world)
  runcard = world.card("wave")
  review = head_review(world, runcard, tmp_path, findings=(LOW,))
  code, out = world.run("judges", "question", "--review", review, "--cap", "--runcard", runcard)
  assert code == 0, out
  assert Path(out.splitlines()[0]).read_text(encoding="utf-8") == (
      f"## Q1 {review} is at its cap\n- (a) one more round\n- (b) stop\n- (c) redesign — the head is at its cap after 1 rounds\n")


@pytest.mark.parametrize("case, args, message", [
    ("ci", ["--review", "{review}", "--round", "1", "--reason", "foreman-1-1=flaky"],
     "question: foreman-1-1 is the CI finding"),
    ("low", ["--review", "{review}", "--round", "1", "--reason", "change-review-1-2=cosmetic"],
     "question: change-review-1-2 is low"),
    ("unknown", ["--review", "{review}", "--round", "1", "--reason", "design-1-9=x"],
     "question: design-1-9 is not in round 1"),
])
def test_judges_question_refusals(world, tmp_path, case, args, message):
  seed(world)
  runcard = world.card("wave")
  review = head_review(world, runcard, tmp_path)
  put(world, {"launches": [{"round": 1, "status": "exited 1"}]}, "launches", "U07")
  before = sorted(str(p) for p in world.artifacts.rglob("*.md"))
  code, out = world.run("judges", "question", *[a.format(review=review) for a in args], "--runcard", runcard)
  assert code == 1 and message.format(review=review) in out, out
  assert sorted(str(p) for p in world.artifacts.rglob("*.md")) == before


def test_interface_deviation_fan_out(world):
  seed(world)
  runcard = world.card("wave")
  comment(world, 123, INTERFACE_COMMENT)
  comment(world, 124, "**Deviation (dod):** item 2 cannot run offline\n**Builder status:** BLOCKED\n- (a) mark item 2 CI-only\n")
  code, out = world.run("judges", "question", "--unit", "U07", "--blocked", "123", "--runcard", runcard)
  assert code == 0 and out.splitlines()[1] == "consumers: #412", out
  code, out = world.run("judges", "question", "--unit", "U07", "--blocked", "124", "--runcard", runcard)
  assert code == 0 and len(out.splitlines()) == 1, out


REFERENCE = ROOT / "skills/judges/references/leavemealone.md"
ROWS = [
    ("--review <id> --round <n>", "finding upheld",
     'superegm decision rule --unit <U> --decision <did> --ruling "<fid> finding upheld" --by judges:<panel> --runcard <card>'),
    ("--review <id> --round <n>", "finding overruled",
     "superegm review settle --review <id> --finding <fid> --disposition contested --judges <panel> --runcard <card>"),
    ("--review <id> --cap", "continue one bounded round",
     "superegm review rule --review <id> --ruling continue --judges <panel> --runcard <card>"),
    ("--review <id> --cap", "one more round",
     "superegm review rule --review <id> --ruling continue --judges <panel> --runcard <card>"),
    ("--review <id> --cap", "accept the remainder",
     "superegm review rule --review <id> --ruling accept --judges <panel> --runcard <card>"),
    ("--review <id> --cap", "stop",
     "superegm review rule --review <id> --ruling stop --judges <panel> --runcard <card>"),
    ("--unit <U> --decision D<n>", "(x)",
     'superegm decide --unit <U> --decision D<n> --answer "(x)" --judges <panel> --runcard <card>'),
    ("--unit <U> --blocked", "<option>",
     'superegm decision rule --unit <U> --decision <did> --ruling "<option>" --by judges:<panel> --runcard <card>'),
]
ROWS += [
  ("--review <id> --round <n>", "redesign — <why>",
   'superegm decision rule --unit <U> --decision <did> --ruling "redesign — <why>" --by judges:<panel> --runcard <card>'),
  ("--review <id> --cap", "redesign — <why>",
   "superegm review rule --review <id> --ruling stop --judges <panel> --runcard <card>")]


@pytest.mark.parametrize("form, option, command", ROWS)
def test_routing_table_row(world, form, option, command):
  rows = [l for l in REFERENCE.read_text(encoding="utf-8").splitlines() if l.startswith("| `")]
  row = next(l for l in rows if l.startswith(f"| `{form}` | `{option}` |"))
  assert f"`{command}`" in row
  assert not re.search(r"--approve|--request-changes|gh pr merge|merge locally", REFERENCE.read_text(encoding="utf-8"))
  tokens = command.split()[1:]
  sub = [t for t in tokens[:2] if not t.startswith("-")]
  code, usage = world.run(*sub, "--help")  # the harness returns `--help`'s exit 0 and its text
  assert code == 0
  missing = [f for f in tokens if f.startswith("--") and f not in usage]
  assert not missing, (sub, missing)


WIRING = {
    "review-spec": ["judges question --review <id> --round <n> --reason <fid>=<text> --runcard <card>",
                    "judges question --review <id> --cap --runcard <card>"],
    "review-plan": ["judges question --review <id> --round <n> --reason <fid>=<text> --runcard <card>",
                    "judges question --review <id> --cap --runcard <card>"],
    "plan": ["judges question --unit <U> --decision D<n> --runcard <card>",
             'decide --unit <U> --decision D<n> --answer "(<id>)" --judges <panel> --runcard <card>'],
    "wave": ["judges question --review <id> --round <n> --runcard <card>",
             "judges question --review <id> --cap --runcard <card>",
             "judges question --unit <U> --blocked <comment-id> --runcard <card>",
             "judges question --unit <U> --blocked launch <n> --runcard <card>",
             "judges question --unit <U> --blocked closed <n> --runcard <card>",
             "decision open --unit <U> --point <1|2|3> --question <path> --source <source> --runcard <card>",
             "consumers:"],
}
# `judges open` takes `--runcard | --parent` as an exclusive pair (U08); under a skill's card the panel opens with `--parent`.
COMMON = ["judges open --question <path> --evidence <paths> --parent <card>",
          "judges verdict --panel <id>", "${CLAUDE_PLUGIN_ROOT}/skills/judges/references/leavemealone.md",
          "`--leavemealone`", "`config.mode`", "unconverged"]


# the wave skill's section moved to its own reference (the owner's ruling: a 24K skill body is context bloat)
WIRING_FILE = {"wave": "skills/wave/references/leavemealone_mode.md"}


@pytest.mark.parametrize("skill", sorted(WIRING))
def test_leavemealone_wiring(skill):
  body = (ROOT / f"skills/{skill}/SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
  if skill in WIRING_FILE:
    section = (ROOT / WIRING_FILE[skill]).read_text(encoding="utf-8")
  else:
    section = body[body.index("## Leavemealone-mode"):]
  for snippet in WIRING[skill] + COMMON:
    assert snippet in section, (skill, snippet)
  assert "merge" not in section.lower().replace("awaiting merge", "")
  assert "In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first." in body
  assert len(body.encode("utf-8")) <= 24_000


def test_close_writes_closed_at_into_the_handoff_file_and_the_state(world):
  seed(world)
  assert store(world.repo).legacy and not (world.artifacts / "handoffs").exists()
  code, out = world.run("close", "--runcard", world.card("integrate"))
  assert code == 0 and out.strip() == "closed sample-design-abc123; unlanded: U07, U08, U09", out
  closed_at = json.loads((world.artifacts / "state.json").read_text(encoding="utf-8"))["closed_at"]
  assert json.loads((world.artifacts / "handoffs/sample-design-abc123.json").read_text(encoding="utf-8")) == {"id": "sample-design-abc123", "spec": str(world.spec.resolve()), "opened_at": None, "closed_at": closed_at}
  assert f"closed sample-design-abc123 at {closed_at}" in (world.artifacts / "journal.md").read_text(encoding="utf-8")
  assert world.run("close", "--runcard", world.card("integrate"))[0] == 1


def test_close_refuses_a_wave_card_journals_each_unlanded_unit_and_says_already_closed(world):
  """The replaced 1.1 close test's assertions, kept (change-review-1-8)."""
  seed(world)
  state = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))
  state["status"] = {"units": {"U07": {"landed": True}, "U08": {"landed": False}, "U09": {"landed": False}}}
  put(world, state, "state")
  world.gh.issues[410] = {"number": 410, "state": "closed", "labels": []}  # a landed unit's issue is read at close (U32)
  assert world.run("close", "--runcard", world.card("wave"))[0] == 1
  runcard = world.card("integrate")
  code, out = world.run("close", "--runcard", runcard)
  assert code == 0 and out.strip() == "closed sample-design-abc123; unlanded: U08, U09", out
  closed_at = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))["closed_at"]
  assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", closed_at)
  journal = (world.artifacts / "journal.md").read_text(encoding="utf-8")
  assert "close: U08 unlanded\n" in journal and "close: U09 unlanded\n" in journal
  assert f"closed sample-design-abc123 at {closed_at}\n" in journal
  code, out = world.run("close", "--runcard", runcard)
  assert code == 1 and f"close: already closed at {closed_at}" in out


@pytest.mark.parametrize("saved, before, after, lines, unlanded", [
  ({"U07": "merged", "U08": "open", "U09": "none"}, ("open", "open", "open"), ("closed", "open", "open", "open"),
   ["close: U07 #410 closed completed", "close: U08 unlanded", "close: U09 unlanded"], "U08, U09"),
  ({"U07": "landed", "U08": "merged", "U09": "merged"}, ("closed", "open", "open"), ("closed", "closed", "closed", "closed"),
   ["close: U07 #410 already closed", "close: U08 #412 closed completed", "close: U09 #415 closed completed", "close: tracking #400 closed completed"], "none")])
def test_close_closes_merged_units_open_issues_and_the_tracking_issue_last(world, saved, before, after, lines, unlanded):
  closable(world, saved, before)
  cid = world.card("integrate")
  code, out = world.run("close", "--note", "patch release", "--runcard", cid)
  assert (code, out.strip()) == (0, f"closed sample-design-abc123; unlanded: {unlanded}") and tuple(world.gh.issues[n]["state"] for n in (410, 412, 415, 400)) == after
  assert world.run("runcard", "close", cid, "--note", "done")[0] == 0
  tail = [l.split(" ", 1)[1] for l in (world.artifacts / "journal.md").read_text(encoding="utf-8").splitlines()][-(len(lines) + 3):]
  assert tail[:-2] == lines + ["close: note patch release"] and tail[-2].startswith("closed sample-design-abc123 at ") and tail[-1] == f"runcard close {cid} note done"


@pytest.mark.parametrize("state, code, line", [
  ("open", 1, "close: U07 is stopped for redesign and #410 is open: close it by hand once the re-planned unit is filed"),
  ("closed", 0, "closed sample-design-abc123; unlanded: U07, U08, U09")])
def test_close_refuses_while_a_redesign_units_issue_is_open(world, state, code, line):
  seed(world)
  put(world, {"dispatch_id": None, "rounds": [], "decisions": [], "rulings": [], "stopped": {"by": "owner", "reason": "redesign — why", "at": "t", "brief": "/b.md"}}, "foreman", "U07")
  world.gh.issues[410] = {"number": 410, "id": 1, "body": "", "labels": [], "state": state, "state_reason": None}
  got, out = world.run("close", "--runcard", world.card("integrate"))
  assert (got, out.strip()) == (code, line), out
  assert f"close: U07 stopped for redesign: #410 {state}" in (world.artifacts / "journal.md").read_text(encoding="utf-8")


def test_integrate_skill_body():
  text = (ROOT / "skills/integrate/SKILL.md").read_text(encoding="utf-8")
  front, body = text.split("---", 2)[1:]
  assert "disable-model-invocation: true" in front and "effect_kinds: [state-store, start-session, github-write, destructive-local]" in front
  for snippet in [
      "runcard open --skill integrate --artifact <spec-path>",
      # `status` serves the integrate card (I-4): no wave card, so `wave_number` never counts one.
      "status --wait 1 --runcard <card>",
      "review open --kind integrate --artifact <spec-path> --reviewers <config.reviewers.integrate> --runcard <card>",
      "GH_HOST=github.com gh pr diff <n> -R OWNER/NAME",  # the handoff's own PRs (U20)
      "review record --review <id> --round 1",
      "review status --review <id> --runcard <card>",
      "review settle --review <id> --finding <fid> --disposition escalated --runcard <card>",
      "(from integrate, review <id>)",
      "approve-spec --spec <spec-path> --amend-units --runcard <card>",
      "close --runcard <card>",
      "runcard close <card>",
      "`--close`", "nothing to escalate", "every unlanded unit",
      "`plan` → `review-plan` → `file` → `wave`",
      "In Claude Code or Cowork, read `${CLAUDE_PLUGIN_ROOT}/docs/claude.md` first.",
  ]:
    assert snippet in body, snippet
  assert not re.search(r"--approve|--request-changes|gh pr merge(?! --admin)|merge locally", body)
  assert len(body.encode("utf-8")) <= 24_000


DOCS = {
    "docs/index.md": ["SuperEGM", "](getting_started.md)", "](claude.md)", "](faq.md)", "](privacy.md)", "](releases.md)"],
    "docs/getting_started.md": ["/superegm:brainstorming", "/superegm:review-spec", "/superegm:plan", "/superegm:review-plan",
                                "/superegm:file", "/superegm:wave", "/superegm:integrate", "/superegm:judges",
                                ".superegm/config.json", "--leavemealone", "merge", "builder's App",
                                '"Before the first run" step 1', "`owners`", "`owner_team`", "`<org>/<slug>`", "`pr_block_file`", "`superegm doctor`"],
    "docs/claude.md": ["omitClaudeMd", "SubagentStart", "SUPEREGM_ROLE", "SUPEREGM_GOLDFISH_MODEL", "claude -p",
                       "config.builder.profile_dir", "GH_TOKEN", "superegm:judge", "superegm:foreman", "git worktree add",
                       '"Before the first run" step 1', "config.owners", "config.owner_team", "config.pr_block_file", "no hooks", "`superegm doctor`"],
    "skills/plan/references/handoff_config.md": ["`.superegm/config.json`", "superegm:unit", *(
        f"| `{key}` |" for key in ("repo", "base", "artifacts_dir", "mode", "max_in_flight", "labels.stopped", "issue_template", "tracking_issue_title",
                                   "banned_terms", "fix_request_mention", "allowed_mentions", "reviewers", "astra", "judges", "builder", "ci_wait_minutes",
                                   "owners", "owner_team", "pr_block_file"))],
    "docs/faq.md": ["leavemealone-mode", "builder identity", "Nothing is merged by a machine"],
    "docs/privacy.md": ["claudex-loop", "question file", "`builder.app`", "config.astra", "artifacts_dir", "banned_terms"],
    "docs/releases.md": ["python3 scripts/prepare_release.py --tag v1.2.0", "superegm-1.2.0.zip", "SHA256SUMS",
                         "`plugin.json`", "`.claude-plugin/plugin.json`"],
}


@pytest.mark.parametrize("path", sorted(DOCS))
def test_docs_content(path):
  text = (ROOT / path).read_text(encoding="utf-8")
  for snippet in DOCS[path]:
    assert snippet in text, (path, snippet)
  assert re.search(r"Modified by SuperEGM \(gsVAM\), 2026: ", text), path


NOTICE = re.compile(r"Modified by SuperEGM \(gsVAM\), 2026: |From superpowers 7\.0\.0 \(MIT\); modified by SuperEGM \(gsVAM\), 2026: ")
SKIP = (".git", ".pytest_cache", "__pycache__", "tests")


def test_readme_install_and_licence():
  readme = readme_text()
  for snippet in ["1. Register the builder's **GitHub App**", "no webhook", "`builder.app`", "one identity per repository",
                  "config.owners", "config.owner_team", "run `superegm doctor` before the first wave", "the refusal `launch` would give"]:
    assert snippet in readme, snippet
  for doc in ("docs/claude.md", "docs/getting_started.md"):
    assert "Contents read and write" not in (ROOT / doc).read_text(encoding="utf-8"), doc
  for snippet in [
      "claude plugin disable egm@egm-astra", "claude plugin disable superpowers@claude-plugins-official",
      "```sh\nclaude plugin marketplace add gsVAM/superegm\nclaude plugin install superegm@superegm\n```",
      "config.builder.profile_dir", "no plugins and no `CLAUDE.md`",
      "restrict", "repository ruleset", "`superegm/**`", "force-push", "`pull_request`",  # I-5: `launch` reads rulesets "SubagentStart", "`LICENSE-MIT`",
  ]:
    assert snippet in readme, snippet
  paragraph = next(p for p in (ROOT / "docs/credits.md").read_text(encoding="utf-8").split("\n\n") if p.startswith("**Licence.**"))
  listed = set(re.findall(r"`([^`]+)`", paragraph)) - {"LICENSE", "LICENSE-MIT"}
  assert all((ROOT / p).is_file() for p in listed), sorted(p for p in listed if not (ROOT / p).is_file())
  carrying = set()
  for path in ROOT.rglob("*"):
    rel = path.relative_to(ROOT)
    if not path.is_file() or any(part in SKIP for part in rel.parts) or rel.parts[:2] == ("docs", "specs"):
      continue  # docs/specs quotes the notice form
    try:
      text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
      continue
    if NOTICE.search(text):
      carrying.add(rel.as_posix())
  assert "README.md" in carrying
  # shortcut: tests/ are compared by existence only, since test files quote the notice text; drop the exclusion
  # when the notice tests stop quoting it
  assert {p for p in listed if not p.startswith("tests/")} == carrying, sorted(listed ^ carrying)


REMOVED = ["egm-bootstrap", "synthesizer", "bootstrap_orchestrator", "distributions/claude", "EGM_PANEL", "EGM_ASTRA",
           "EGM_GOLDFISH", ".egm/handoff.json", "egm-review-loop", "egm-resolve", "egm-handoff", "egm-wave",
           "egm_handoff.py", "handoff_state.json", "--published", "gate --accept", "merge locally", "Merge back locally",
           "/egm:", "codex plugin", "docs/codex.md", "docs/harnesses.md", "ChatGPT", "Antigravity",
           ".codex-plugin", "egm-openai", "egm-claude", "attestation", "foreman_<unit-id>_state.json", "--defer", "defer ",
           "head-moved", "rebase-only", "concepts_brief.md", "design_draft.md", "Stage 7", "Stage 9"]
MINE = ["README.md", "docs/index.md", "docs/getting_started.md", "docs/claude.md", "docs/faq.md", "docs/privacy.md",
        "docs/releases.md", "scripts/prepare_release.py", "tests/unit/test_releases.py", "skills/review-spec/SKILL.md",
        "skills/review-plan/SKILL.md", "skills/plan/SKILL.md", "skills/wave/SKILL.md", "skills/integrate/SKILL.md",
        "skills/wave/references/decision_points.md", "skills/wave/references/rulings.md",
        "skills/wave/references/leavemealone_mode.md",
        "skills/judges/references/leavemealone.md", "skills/plan/scripts/superegm/judges.py",
        "skills/plan/scripts/superegm/close.py", "skills/plan/references/handoff_config.md"]


@pytest.mark.parametrize("path", MINE)
def test_no_removed_mechanism_named(path):
  text = (ROOT / path).read_text(encoding="utf-8")
  hits = [term for term in REMOVED if re.search(r"(?<!SUPER)" + re.escape(term), text)]  # SUPEREGM_* stays
  assert not hits, (path, hits)


# ---------------------------------------------------------------- U15: the App path's prose

PROSE_ROWS = [
  ("docs/setup.md", "Register the builder's **GitHub App**", True), ("docs/setup.md", "visibility `Only on this account`", True),
  ("docs/setup.md", "`contents: write`, `pull_requests: write`, `issues: write`, `metadata: read`", True), ("docs/setup.md", "`SUPEREGM_APP_KEY`", True),
  ("skills/plan/scripts/superegm/init.py", "Register the builder's GitHub App as docs/setup.md", True),
  ("docs/claude.md", "`superegm-no-token`", True), ("docs/claude.md", "`{{gh}}`", True), ("docs/faq.md", "GitHub App", True), ("docs/privacy.md", "the builder session can read the key file", True),
  ("skills/plan/references/handoff_config.md", '"app": null', True),
  ("skills/wave/references/builder_orders.md", "`{{gh}} pr create --draft`", True), ("skills/wave/references/builder_orders.md", "`gh pr", False),
]


@pytest.mark.parametrize("path, needle, present", PROSE_ROWS)
def test_the_app_path_prose(path, needle, present):
  assert (needle in (ROOT / path).read_text(encoding="utf-8")) is present, (path, needle)


REDESIGN_PROSE = [("skills/wave/references/decision_points.md", "redesign — <one sentence why>"), ("skills/wave/references/decision_points.md", ".brainstorm.md"),
                  ("skills/wave/references/decision_points.md", "stopped for redesign"),
                  ("skills/integrate/SKILL.md", "stopped for redesign"), ("skills/integrate/SKILL.md", "closes it by hand"),
                  ("skills/brainstorming/SKILL.md", "brainstorm brief"), ("skills/brainstorming/SKILL.md", "whose issue is still open"),
                  ("skills/brainstorming/SKILL.md", "naming the handoff"), ("skills/brainstorming/SKILL.md", "never offered")]


@pytest.mark.parametrize("path, needle", REDESIGN_PROSE)
def test_the_redesign_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), (path, needle)


def test_the_point_one_redesign_waits_for_the_verdict_and_the_by_hand_ruling_is_told():
  panel = (ROOT / "skills/judges/references/leavemealone.md").read_text(encoding="utf-8")
  assert "held until the verdict" in panel and "the first question converged on `redesign`" in panel
  assert "ruled by hand with `--posted`" in (ROOT / "skills/wave/references/decision_points.md").read_text(encoding="utf-8")
  assert "the `Spec:` range" in (ROOT / "skills/brainstorming/SKILL.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- U118: the 1.3 docs and README (1.3 design section 7)

def visible(path):
  """A document's text with its HTML comments (the provenance notices) left out, whitespace folded: a notice
  quoting what a test looks for must not satisfy it."""
  paths = README_PAGES if path == "README.md" else (path,)  # README.md: the landing page and the docs pages its sections moved to
  return " ".join(" ".join(re.sub(r"<!--.*?-->", "", (ROOT / p).read_text(encoding="utf-8"), flags=re.DOTALL).split()) for p in paths)


def test_readme_is_a_public_description():
  # the README describes what SuperEGM is and how to set it up: every section stands, with the settings table, the hygiene table and the cited figures, and no release history (no what's-new or fixed-in section, no version note); readme: README.md's text, whitespace folded, its provenance comments left out
  readme = visible("README.md")
  for s in ("## Lineage: every piece of work is a track", "## Staleness: the sweep",
            "### Three hygiene tools, three jobs",
            "### Instructions and reference documents", "### Custom reviewers", "### The round cap", "### The chain and the inbox",
            "### Answers in words", "### Medium triage", "### Post-mortem", "### Main settings",
            "| `builder.precheck_attempts` | `3` |", "| `builder.stall_minutes` | `60` |",
            "developers.googleblog.com/agent-distraction", "13%", "94%", "83%",
            "70% more steps, 77% more tokens and 105% more wait time", "more than 95%"):
    assert s in readme, s
  for absent in ("What's new", "Fixed in", "Config keys added", "since 1.", "New in"):
    assert absent not in readme, absent
  assert not re.search(r"(?<![\d.])1\.[0-3](?:\.\d)?(?!\d)", readme), re.search(r".{40}(?<![\d.])1\.[0-3](?:\.\d)?(?!\d).{40}", readme)


def test_readme_matches_what_1_3_ships():
  # the sweep reads TODOs, specs and rules files; tracks have the spec's kinds, no wave track, and a closed handoff's evidence; no placeholder bot-commit count; a builder stalls after 60 minutes; a head's proceed names its head
  readme = " ".join(readme_text().split())
  for absent in ("TODOs, plans", "plans and specs", "for 30 minutes", "A release, a wave,", '"Wave ', "with the merged pull requests as evidence",
                 "A `**Ruling:** proceed — <reason>` ends any review"):
    assert absent not in readme, absent
  assert "TODOs, specs and rules files" in readme and "`closed <YYYY-MM-DD>; <k> units landed, <m> not`" in readme
  assert "`release`, `handoff`, `unit`, `respec`, `fix`, `feature`, `redesign` or `other`" in readme
  assert "N are by" not in readme and "N were made by" not in readme and "no new commit for 60 minutes" in readme
  assert "`**Ruling:** proceed <sha7> — <reason>`" in readme


def test_readme_fixes_255_rows():
  # #255 astra-5-1, astra-5-2, change-review-5-2 and codebase-details-5-1, and L4's --admin merge of the plan PR
  readme = " ".join(readme_text().split())
  assert "keep units off each other" not in readme and "a code dependency needs an explicit blocker" in readme
  assert "the live `config.mode`" in readme and "turns escalation off for later rounds" in readme
  assert "accepting a head" not in readme and "a head's decision point 5" in readme and "--admin" in readme


@pytest.mark.parametrize("path, needles", [
    ("README.md", ("/superegm:retro", "/superegm:sweep", "superegm track", "superegm-push", "`managed:`",
                   "`**Note:**`", "`# Owner notes`", "an edited comment is left out")),
    ("docs/claude.md", ("/superegm:retro", "/superegm:sweep", "superegm track", "`superegm:sweeper`",
                        "`Bash(<bin>/superegm-push:*)`", "`managed:`")),
])
def test_docs_name_what_1_3_adds(path, needles):
  # both documents cover the retro, the sweep, tracks, the builder's push script and doctor's managed: line; README.md names the owner's **Note:** form and the edited-comment rule; docs/claude.md names the sweeper adapter and the push entry; text: the file's text
  text = visible(path)  # the body, not the provenance comment that names some of the same things
  assert all(n in text for n in needles), [n for n in needles if n not in text]


@pytest.mark.parametrize("path", ["docs/privacy.md", "resources/astra_lane.md"])
def test_data_notices_list_amendments(path):
  # L36: the brief's `# Amendments` section leaves the machine through the Astra lane, before `# Prior round`, and both data notices list it; text: the file's text
  text = visible(path)  # the body: the provenance comment at the top names `# Amendments` and `# Prior round` too
  assert "# Amendments" in text and text.index("# Amendments") < text.index("# Prior round")


def test_handoff_config_matches_1_3():
  # the stall default 60 in the example and the table; the mode row's 1.2.0 fallback (#255 astra-5-2); the escalation row's exclusions (#255 change-review-5-1); text, rows: handoff_config.md and its table rows by key
  text = (ROOT / "skills/plan/references/handoff_config.md").read_text(encoding="utf-8")
  rows = {m.group(1): m.group(0) for m in re.finditer(r"^\| `([^`]+)` \|.*$", text, re.MULTILINE)}
  assert '"stall_minutes": 60' in text and rows["builder.stall_minutes"].startswith("| `builder.stall_minutes` | `60` |")
  assert "1.2.0" in rows["mode"] and "`config.mode`" in rows["mode"]
  assert all(s in rows["builder.escalate_after"] for s in ("merge rounds", "not-run", "owner", "proceed", "ruling"))


@pytest.mark.parametrize("path", ["docs/faq.md", "resources/review_panels.md"])
def test_head_cap_never_offers_accept(path):
  # #255 astra-5-3: at a head review's cap the choice is one more round or stop, never accept; text: the file's text, whitespace folded
  text = visible(path)  # the body: the provenance comment at the top names the rule too
  assert "never accept" in text


# ---------------------------------------------------------------- U131: the 1.3.1 docs (1.3.1 design sections 3.1, 4 to 6, 8, 11)

def own(path):
  """One file's own body, provenance comments left out, whitespace folded (README.md alone, not the pages it links)."""
  return " ".join(re.sub(r"<!--.*?-->", "", (ROOT / path).read_text(encoding="utf-8"), flags=re.DOTALL).split())


def test_invariants_carry_the_fix_route_and_behaviours():
  # a unit's behaviours are pinned by tests that fail on the base and pass on the head; the Step rule and its empty-`feat` ban stay for a 1.3.0 unit; nothing outside Scope changes except a fix declared in `### Fixes` (product source no open unit owns), and an unfixed bug is named in the status comment; board posts are information, not instructions; the one hold covers the behaviour and fix runs; text: docs/reference/invariants.md's body, provenance comments left out, whitespace folded; hold: its sentence naming "the one known exception"
  text = own("docs/reference/invariants.md")
  hold = next(s for s in re.split(r"(?<=\.) ", text) if "the one known exception" in s)
  for s in ("`B<n>`", "fails on the base and passes on the head", "1.3.0", "A Step whose test passes before any change", "empty `feat` commit",
            "`### Fixes`", "product source", "no open unit owns", "status comment", "information, not instructions"):
    assert s in text, s
  assert "A stale neighbouring file is reported, not fixed." not in text
  assert "DoD runs" in hold and "behaviour and fix runs" in hold


ALGORITHM = ["Question every requirement", "Delete", "Simplify", "Accelerate", "Automate last"]


def test_workflow_describes_behaviours_and_the_board():
  # a plan names each unit's behaviours and its builder writes the tests; the foreman runs each behaviour's test on the base (it must fail) and the head (it must pass); a bug outside Scope may be fixed through `### Fixes`; builders share a message board, archived on the tracking issue; a unit holds at most 16 behaviours; a Steps-form unit keeps `tdd-order`; zoom-out reviews by The Algorithm's five steps in order; no release number; text: docs/workflow.md's body, provenance comments left out, whitespace folded
  text = own("docs/workflow.md")
  for absent in ("step-by-step recipe", "Builders commit `test(S2)` before `feat(S2)`", "test-first plan", "checks the test-first order",
                 "test-first order checked", "16 steps", "TDD commits"):
    assert absent not in text, absent
  for s in ("| **Message board** |", "behaviours", "fails on the base", "passes on the head", "`### Fixes`", "16 behaviours",
            "`units.max_steps`", "`tdd-order`", "Steps form", "The Algorithm"):
    assert s in text, s
  at = [text.find(step, text.index(ALGORITHM[0])) for step in ALGORITHM]
  assert -1 not in at and at == sorted(at)
  assert "1.3.1" not in text and "1.3.0" not in text


OLD = ("test-first plan", "with the test code written out", "checks test-first order", "The unit's commits, test first", "16 steps")


@pytest.mark.parametrize("path, needles, absent", [
    ("README.md", ("behaviours", "fails on the base", "passes on the head", "outside its Scope", "message board", "The Algorithm"),
     OLD + ("parallel: test first", "1.3.1")),
    ("docs/why.md", ("behaviours",), OLD),
    ("docs/practices.md", ("behaviours",), OLD),
    ("docs/claude.md", ("`superegm-messages`", "`Bash(<bin>/superegm-messages:*)`", "`superegm messages`", "`messages.jsonl`",
                        "`messages-archive.json`", "`# Message board`", "`board hooks: ran`", "`board hooks: did not run`"), ()),
    ("docs/getting_started.md", ("`board hooks:`", "behaviours"), ("one TDD plan per unit",)),
    ("docs/faq.md", ("message board", "information, not instructions", "`### Fixes`"), ()),
])
def test_pages_carry_the_builder_contract(path, needles, absent):
  # each page in Scope names the builder contract of spec §3.1 to §8 and drops the test-first-only wording; text: the page's own body (README.md alone, not the pages it links), provenance comments left out, whitespace folded
  text = own(path)
  assert all(n in text for n in needles), [n for n in needles if n not in text]
  assert not any(a in text for a in absent), [a for a in absent if a in text]
