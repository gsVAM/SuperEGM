# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: the close subcommand (spec section 12): `closed_at`, every unlanded unit journaled;
# it refuses while a redesign-stopped unit's issue is open (one GitHub read per such unit); `write_closed`, `closed_at` in the state and handoffs/<id>.json (U20).
# a merged unit's open issue and, all landed, the tracking issue closed as completed; `--note` (U32); the follow-ups block (U51);
# U111's merge read from GitHub saved into `units.<U>.pr.merged_at` (1.3 design section 3.10); U127's archive (1.3.1 design section 6.4): the message board posted on the tracking issue before `closed_at`, its split recorded in `messages-archive.json` under the board's lock.

"""superegm close [--note <text>]: close the handoff under an integrate card. GitHub reads: each redesign-stopped
unit's issue (each read journaled; one open, it refuses with `state.json` untouched and nothing closed), each unlanded unit's recorded PR through `gh api repos/<repo>/pulls/<n>` (merged lands it for this close, and a `merged_at` the read carries is saved into an existing `units.<U>.pr` object of that PR number for `clean --auto`, before `closed_at`) and each landed unit's issue;
GitHub writes: `gh issue close --reason completed` of each landed unit's open issue and, every unit landed, of
the tracking issue, each journaled (an already-closed issue reads as done); the handoff's message board as comments on the tracking
issue, whether or not it is closed (`archive`, spec section 6.4); `--note` journaled as
`close: note <text>`; then `closed_at` written last, once, in its `state.json` and its `handoffs/<id>.json`
(`write_closed`, spec section 7; a legacy handoff's file is written the first time)."""

import json
import os
from pathlib import Path

import superegm as core
from superegm import messages, review

WRITES = frozenset({"state", "handoffs", "messages_archive"})  # the store kinds this subcommand writes
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset({"integrate"})  # the skills whose card this subcommand accepts
AT_SHOWN = 40  # characters of a post's timestamp the archive shows: a second's fraction to the nanosecond and a zone fit


def register(subparsers):
  p = core.add_parser(subparsers, "close", "close the handoff: close each merged unit's open issue and, all landed, the tracking issue "
                       "on GitHub (completed), journal every unlanded unit, write closed_at last")
  p.add_argument("--note", help="a note journaled as `close: note <text>`")
  p.set_defaults(run=run, writes=WRITES)


def run(args):
  core.require_runcard(args, SKILLS)
  st = core.store(core.git_toplevel(Path.cwd()))
  state = core.load_state(st.root)
  if state.get("closed_at"):
    raise core.HandoffError(f"close: already closed at {state['closed_at']}")
  if not state.get("handoff_id"):
    raise core.HandoffError("close: no handoff in this store")
  # A unit stopped for redesign keeps its issue open until the owner closes it by hand: one read each, all
  # journaled, then the refusal, before any write.
  refusals = []
  for uid, record in sorted((state.get("units") or {}).items()):
    if not (core.load_foreman(st, uid).get("stopped") or {}).get("brief"):
      continue
    number = record["number"]
    issue = core.gh_json(["api", f"repos/{st.config['repo']}/issues/{number}"]) or {}
    core.journal(st, f"close: {uid} stopped for redesign: #{number} {issue.get('state')}")
    if issue.get("state") == "open":
      refusals.append(f"close: {uid} is stopped for redesign and #{number} is open: "
                      "close it by hand once the re-planned unit is filed")
  if refusals:
    print("\n".join(refusals))
    return 1
  # The landed set is `status --wait`'s last snapshot; an unlanded unit's recorded PR is read once, a merged one
  # landing it for this close (the saved `landed` stays as saved), and a landed unit's open issue is closed.
  repo = st.config["repo"]
  saved = (state.get("status") or {}).get("units") or {}
  unlanded = []
  for uid, record in sorted((state.get("units") or {}).items()):
    unit = saved.get(uid) or {}
    landed = bool(unit.get("landed"))
    if not landed and unit.get("pr"):
      pull = core.gh_json(["api", f"repos/{repo}/pulls/{unit['pr']}"]) or {}
      landed = bool(pull.get("merged"))
      if landed and pull.get("merged_at"):
        save_merge(st, uid, unit["pr"], pull["merged_at"])
    if not landed:
      unlanded.append(uid)
      core.journal(st, f"close: {uid} unlanded")
    elif record.get("number"):
      close_issue(st, repo, uid, record["number"])
  tracking = (state.get("tracking") or {}).get("number")
  archive(st, state, repo, tracking)
  if tracking and not unlanded:
    close_issue(st, repo, "tracking", tracking)
  if args.note:
    core.journal(st, f"close: note {args.note}")
  # The handoff's triage follow-ups (spec section 5.2), units sorted, rows in record order: one journal line each.
  rows = [f"{uid} {r['fid']} (round {r['round']}, pattern {r['pattern']}): {r['claim']}"
          for uid in sorted(state.get("units") or {}) for r in core.load_foreman(st, uid).get("followups") or []]
  for row in rows:
    core.journal(st, f"close: follow-up {row}")
  state = core.load_state(st.root)  # read again after the GitHub reads: another writer's record (a `status --watch`) is kept
  write_closed(st, state, None)
  print(f"closed {state['handoff_id']}; unlanded: {', '.join(unlanded) or 'none'}")
  if rows:
    print("\n".join(["Follow-ups:", *(f"- {row}" for row in rows)]))
  return 0


def archive(store: core.Store, state: dict, repo: str, tracking) -> None:
  """The handoff's message board posted on the tracking issue (spec section 6.4), before `closed_at`. Under the board's lock
  the valid posts are read and the parts recorded in `messages-archive.json` (none for an empty board), so no post lands
  between the read and the record and `messages post` refuses from then on; the recorded parts are then posted."""
  from superegm.apply import body_file  # at call time: that module's import chain reaches this one
  hid = state["handoff_id"]
  path = core.handoff_store(store, hid).path("messages_archive")
  with messages.locked(store, hid):  # `valid_posts` takes no lock; nothing called inside takes it again
    if not path.exists():
      posts = messages.valid_posts(store, hid)
      core.atomic_write(path, {"handoff": hid, "posts": len(posts), "parts": split(posts)})
  try:
    parts = json.loads(core.read_text(path))["parts"]
    assert isinstance(parts, list) and all(isinstance(part, str) and part for part in parts)
  except (ValueError, KeyError, TypeError, AssertionError) as error:
    raise core.HandoffError(f"close: {path}: the archive records no list of parts") from error
  if not parts:
    return
  if not tracking:  # the archive stays recorded; a rerun posts it once `apply` has filed the tracking issue
    raise core.HandoffError(f"close: the board of {hid} holds posts and the handoff has no tracking issue to post them on")
  me = core.gh_retry(["api", "user", "-q", ".login"]).strip().lower()  # the account `close` posts as
  have = {(comment.get("body") or "").split("\n", 1)[0].rstrip("\r") for comment in core.gh_pages(f"repos/{repo}/issues/{tracking}/comments")
          if ((comment.get("user") or {}).get("login") or "").lower() == me}
  for k, part in enumerate(parts, 1):
    if part.split("\n", 1)[0] in have:  # another account's comment with the marker suppresses nothing
      continue
    name = body_file(part, store.root)
    try:
      core.gh(["issue", "comment", str(tracking), "-R", repo, "--body-file", name])
    finally:
      os.unlink(name)
    core.journal(store, f"close: board part {k}/{len(parts)} posted on #{tracking}")


def split(posts: list) -> list:
  """`posts` as the comments of the archive, oldest first, each post whole and none over `review.COMMENT_LIMIT` bytes: each
  holds `<!-- superegm:messages-archive <k>/<m> -->`, `**Message board** (<n> posts, part <k> of <m>)` (<n> the whole
  board's, the same in every part) and its posts in one fence (no post holds three backticks), a post as
  `[<at> <unit> r<round>[ closing]] <first line>` with its later lines indented four spaces; `[]` for no post."""
  def head(k, m):
    return [f"<!-- superegm:messages-archive {k}/{m} -->", f"**Message board** ({len(posts)} posts, part {k} of {m})", "```"]

  def size(rows):
    return len("\n".join(rows).encode("utf-8")) + 1  # a row's own newline

  budget = review.COMMENT_LIMIT - size(head(9999, 9999) + ["```"])  # a part's header and fence, its numbers at their widest
  groups, used = [], 0
  for post in posts:
    first, *rest = post["text"].split("\n")
    tag = " closing" if post["closing"] else ""
    at = post["at"][:AT_SHOWN]  # a valid timestamp may carry a fraction of any length, which could pass a part's limit alone
    rows = [f"[{at} {post['unit']} r{post['round']}{tag}] {first}"] + [f"    {line}" for line in rest]
    if not groups or used + size(rows) > budget:
      groups.append([])
      used = 0
    groups[-1] += rows
    used += size(rows)
  return ["\n".join(head(k, len(groups)) + rows + ["```"]) for k, rows in enumerate(groups, 1)]


def save_merge(store: core.Store, uid: str, number: int, merged_at: str) -> None:
  """The merge of PR `number` saved for `clean --auto` as `units.<uid>.pr.merged_at`, before `closed_at`: `state.json` read
  again first (a `status --watch` may have recorded another PR while `close` waited on GitHub), and written only into an
  existing `pr` object whose `number` is the PR read."""
  state = core.load_state(store.root)
  record = ((state.get("units") or {}).get(uid) or {}).get("pr")
  if isinstance(record, dict) and record.get("number") == number:
    record["merged_at"] = merged_at
    core.atomic_write(store.path("state"), state)


def close_issue(store: core.Store, repo: str, label: str, number: int) -> None:
  """Read issue `number` once and, open, close it as completed; journaled either way (a re-run reads a
  closed issue as done)."""
  issue = core.gh_json(["api", f"repos/{repo}/issues/{number}"]) or {}
  if issue.get("state") == "open":
    core.gh_retry(["issue", "close", str(number), "--reason", "completed", "-R", repo])
    core.journal(store, f"close: {label} #{number} closed completed")
  else:
    core.journal(store, f"close: {label} #{number} already closed")


def write_closed(store: core.Store, state: dict, reason: str | None) -> None:
  """`close`'s write (spec section 7): `closed_at` into the handoff's `state.json` and its
  `handoffs/<id>.json` (written for a legacy handoff the first time), journaled; `reason` names a close
  other than `close`'s own (`voided`: `approve-spec --void` on a handoff with no filed unit)."""
  hid = state.get("handoff_id") or store.handoff_id
  state["closed_at"] = core.now_iso()
  core.atomic_write(store.path("state"), state)
  path = store.path("handoffs", hid)
  record = json.loads(core.read_text(path)) if path.is_file() else \
      {"id": hid, "spec": (state.get("design") or {}).get("path"), "opened_at": None, "closed_at": None}
  core.atomic_write(path, record | {"closed_at": state["closed_at"]})
  core.journal(store, f"closed {hid} at {state['closed_at']}" + (f" (closed: {reason})" if reason else ""))
