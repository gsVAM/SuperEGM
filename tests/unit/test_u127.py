# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U127's tests (1.3.1 design section 6.4, the archive): `close` posts the handoff's message board on the tracking issue before `closed_at`, in comments of at most `review.COMMENT_LIMIT` bytes, the split recorded in `messages-archive.json` before any is posted, a rerun posting the recorded parts `close`'s own account has not.

"""U127: the archive `close` posts on the tracking issue (1.3.1 design section 6.4)."""

import json
import re
from collections import namedtuple
from pathlib import Path

import pytest

from conftest import REPO
from superegm import atomic_write, close, review, store

Run = namedtuple("Run", "code out")  # a `world.run` answer

HID = "sample-design-abc123"
BOT = "close-bot"  # the account `close` posts as
AT = "2026-12-26T10:00:00Z"
THREE = [("U07", 1, False, "one"), ("U08", 1, True, "two\nlines"), ("U09", 2, False, "three")]


def put(world, obj, *key):
  path = store(world.repo).path(*key)
  if isinstance(obj, str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj, encoding="utf-8")
  else:
    atomic_write(path, obj)
  return path


def board_line(unit, rnd, closing, text):
  return json.dumps({"at": AT, "unit": unit, "round": rnd, "closing": closing, "text": text}) + "\n"


def arrange(world, rows=None, units=("U07", "U08", "U09")):
  """A handoff on tracking issue #400 whose U07 landed, U08 and U09 not, its board `rows` (None: no board file), and a fake
  GitHub that serves `close`'s reads, `gh issue comment` (comments of the account BOT, in `world.gh.comments[400]`) and
  the account lookup. Returns the list of comment attempts."""
  put(world, {"handoff_id": HID, "design": {"path": str(world.spec.resolve())}, "tracking": {"number": 400},
              "units": {"U07": {"number": 410}, "U08": {"number": 412}, "U09": {"number": 415}},
              "status": {"units": {"U07": {"landed": True}, "U08": {"landed": False}, "U09": {"landed": False}}}}, "state")
  put(world, {"units": {u: {} for u in units}}, "units")
  if rows is not None:
    put(world, "".join(board_line(*row) for row in rows), "messages")
  for number in (400, 410, 412, 415):
    world.gh.issues[number] = {"number": number, "state": "closed" if number == 410 else "open", "labels": []}
  attempts = []

  def issue(args, cwd, token=None):
    if args[1] != "comment":
      return world.gh.do_issue(args)
    assert args[2] == "400" and args[3:5] == ["-R", REPO], args
    attempts.append(args)
    if world.fail_comment == len(attempts):
      return 1, "", "gh: Validation Failed (HTTP 422)"
    body = Path(args[args.index("--body-file") + 1]).read_text(encoding="utf-8")
    comments = world.gh.comments.setdefault(400, [])
    comments.append({"id": 9000 + len(comments), "user": {"login": BOT}, "body": body})
    return world.gh.ok(text=f"https://github.com/{REPO}/issues/400#issuecomment-{comments[-1]['id']}\n")

  def api(args, cwd, token=None):
    return world.gh.ok(text=f"{BOT}\n") if world.gh.endpoint_of(args) == "user" else world.gh.do_api(args)
  world.fail_comment = None
  world.gh.extend("issue", issue)
  world.gh.extend("api", api)
  return attempts


def bodies(world):
  """The bodies on #400 by `close`'s own account, in posting order."""
  return [c["body"] for c in world.gh.comments.get(400, []) if c["user"]["login"] == BOT]


def archive_of(world):
  return store(world.repo).path("messages_archive")


@pytest.mark.parametrize("case", ["board", "empty board", "no messages.jsonl", "redesign refusal"])
def test_close_posts_the_board_on_the_tracking_issue(world, case):
  rows = None if case == "no messages.jsonl" else [] if case == "empty board" else THREE
  attempts = arrange(world, rows)
  if case == "redesign refusal":
    put(world, {"dispatch_id": None, "rounds": [], "decisions": [], "rulings": [],
                "stopped": {"by": "owner", "reason": "redesign — why", "at": "t", "brief": "/b.md"}}, "foreman", "U07")
    world.gh.issues[410]["state"] = "open"
  assert close.WRITES == frozenset({"state", "handoffs", "messages_archive"})
  code, out = world.run("close", "--runcard", world.card("integrate"))
  posted = bodies(world)
  state = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))
  archive = archive_of(world)
  assert len(attempts) == len(posted)
  if case == "no messages.jsonl":
    assert code == 0 and posted == [] and out.strip() == f"closed {HID}; unlanded: U08, U09"
    assert not any(call[:2] == ["api", "user"] or call[:2] == ["issue", "comment"] for call in world.gh.calls)
    return
  if case == "empty board":  # recorded with no parts, so `messages post` refuses from here on
    assert code == 0 and posted == [] and state["closed_at"] and archive.is_file()
    assert json.loads(archive.read_text(encoding="utf-8"))["parts"] == []
    return
  if case == "redesign refusal":
    assert code == 1 and posted == [] and "closed_at" not in state and not archive.exists()
    return
  assert code == 0 and len(posted) == 1 and state["closed_at"] and archive.is_file()
  lines = posted[0].splitlines()
  assert lines[0] == "<!-- superegm:messages-archive 1/1 -->" and lines[1] == "**Message board** (3 posts, part 1 of 1)"
  fenced = posted[0].split("```", 1)[1].rsplit("```", 1)[0]
  assert all(t in fenced for t in ("one", "two", "lines", "three", "U07 r1", "U08 r1", "U09 r2"))
  tracking_issue_state = world.gh.issues[400]["state"]
  assert tracking_issue_state == "open"


def long_board():
  """300 U08 round 1 posts, each its number zero-padded to four digits, a space and 495 "é" (500 characters, about 1,000 bytes)."""
  return [("U08", 1, False, f"{n:04d} " + "é" * 495) for n in range(1, 301)]


def test_archive_parts_stay_under_the_comment_limit(world):
  arrange(world, long_board())
  code, out = world.run("close", "--runcard", world.card("integrate"))
  assert code == 0, out
  bodies_ = bodies(world)
  m = len(bodies_)
  assert m >= 2 and all(len(b.encode("utf-8")) <= review.COMMENT_LIMIT for b in bodies_)
  assert [b.splitlines()[0] for b in bodies_] == [f"<!-- superegm:messages-archive {k}/{m} -->" for k in range(1, m + 1)]
  assert [b.splitlines()[1] for b in bodies_] == [f"**Message board** (300 posts, part {k} of {m})" for k in range(1, m + 1)]  # D2 (a)
  assert re.findall(r"\b(\d{4}) é", "".join(bodies_)) == [f"{n:04d}" for n in range(1, 301)]


def test_close_rerun_posts_only_the_missing_parts(world, tmp_path):
  attempts = arrange(world, long_board())
  world.fail_comment = 2  # GitHub refuses the second comment `close` posts
  card = world.card("integrate")
  first = Run(*world.run("close", "--runcard", card))
  state_after_first = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))
  m = int(re.fullmatch(r"<!-- superegm:messages-archive 1/(\d+) -->", bodies(world)[0].splitlines()[0]).group(1))
  # a stranger opens a comment with part 2's marker
  world.gh.comments[400].append({"id": 1, "user": {"login": "stranger"},
                                 "body": f"<!-- superegm:messages-archive 2/{m} -->\nnot the archive"})
  text = tmp_path / "late.txt"
  text.write_text("a late post", encoding="utf-8")
  late = Run(*world.run("messages", "post", "--unit", "U08", "--round", "1", "--file", str(text)))
  with store(world.repo).path("messages").open("a", encoding="utf-8") as board:  # a valid line, appended behind the lock
    board.write(board_line("U09", 2, False, "zz-direct"))
  rerun = Run(*world.run("close", "--runcard", card))
  own = bodies(world)
  state_after_rerun = json.loads(store(world.repo).path("state").read_text(encoding="utf-8"))
  assert first.code != 0 and "closed_at" not in state_after_first and archive_of(world).is_file()
  assert late.code == 1
  assert sorted(b.splitlines()[0] for b in own) == sorted(f"<!-- superegm:messages-archive {k}/{m} -->" for k in range(1, m + 1))
  assert len(own) == m and "zz-direct" not in "".join(own) and rerun.code == 0 and state_after_rerun["closed_at"]
  assert len(attempts) == m + 1  # part 1, the refused part 2, then parts 2 to m once each


def test_close_refuses_a_board_with_no_tracking_issue_to_post_it_on(world):
  arrange(world, THREE)
  path = store(world.repo).path("state")
  state = json.loads(path.read_text(encoding="utf-8"))
  tracking = state.pop("tracking")  # the plan is graphed and `messages post` runs before `apply` files the tracking issue
  atomic_write(path, state)
  card = world.card("integrate")
  refused = Run(*world.run("close", "--runcard", card))
  assert refused.code == 1 and "tracking issue" in refused.out and bodies(world) == []
  assert "closed_at" not in json.loads(path.read_text(encoding="utf-8"))
  atomic_write(path, state | {"tracking": tracking})  # the tracking issue exists now
  rerun = Run(*world.run("close", "--runcard", card))
  assert rerun.code == 0 and len(bodies(world)) == 1 and json.loads(path.read_text(encoding="utf-8"))["closed_at"]


def test_a_post_with_an_oversized_timestamp_keeps_every_part_under_the_comment_limit(world):
  arrange(world, [("U08", 1, False, "first")])
  with store(world.repo).path("messages").open("a", encoding="utf-8") as board:  # valid to `valid_post`: a fraction of any length
    board.write(json.dumps({"at": "2026-12-26T10:00:00." + "0" * 70_000 + "Z", "unit": "U09", "round": 1, "closing": False,
                            "text": "one"}) + "\n")
    board.write(board_line("U09", 2, False, "last"))
  code, out = world.run("close", "--runcard", world.card("integrate"))
  assert code == 0, out
  posted = bodies(world)
  assert all(len(b.encode("utf-8")) <= review.COMMENT_LIMIT for b in posted)
  joined = "".join(posted)
  assert all(t in joined for t in ("first", "one", "last")) and "(3 posts," in posted[0]
