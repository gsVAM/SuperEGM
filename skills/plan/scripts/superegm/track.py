# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U113's owned tracks and the `track` subcommand (1.3 design sections 4.1 and 4.3).

"""superegm track: the owned tracks `T<n>` of the store, kept in `<artifacts_dir>/tracks/tracks.json` (spec section 4.1)."""

import json
import re
from pathlib import Path

import superegm as core

WRITES = frozenset(["tracks", "runcards"])  # the store kinds this subcommand writes
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset(["track"])  # the skills whose card this subcommand accepts
KINDS = ("release", "handoff", "unit", "respec", "fix", "feature", "redesign", "other")
WRITING = ("add", "link", "origin", "set")  # the actions that write, under a track card; the others read
STATUSES =("not started", "in progress", "done", "dropped")
CLOSED = ("done", "dropped")  # the statuses that carry evidence
DERIVED_KINDS = ("handoff", "unit", "respec")  # the kinds of the derived tracks, U114's: `add` refuses them
LINK_RE = re.compile(r"^(?:handoff:[A-Za-z0-9._-]+|unit:U\d{2,}|issue:#\d+|pr:#\d+|spec:\S+|commit:[0-9a-f]{7,40}"
                     r"|review:[A-Za-z0-9._-]+|url:\S+)$")  # the typed link strings of spec section 4.1
OWNED_RE = re.compile(r"^T(\d+)$")
DERIVED_RE = re.compile(r"^(?:h:[A-Za-z0-9._-]+|u:[A-Za-z0-9._-]+/U\d+|r:[A-Za-z0-9._-]+/R\d+)$")  # a derived id's form; that it names a row of the store is U114's check


def register(subparsers):
  p = core.add_parser(subparsers, "track", "add, link and show the owned tracks of the store", runcard=False)
  action = p.add_subparsers(dest="action", required=True)
  a = action.add_parser("add", help="add an owned track and print its id")
  a.add_argument("--kind", required=True, help="one of " + ", ".join(k for k in KINDS if k not in DERIVED_KINDS))
  a.add_argument("--title", required=True)
  a.add_argument("--origin", help="the track this one came from: an owned T<n>, or a derived h:<handoff>, u:<handoff>/<U>, r:<handoff>/R<n>")
  a.add_argument("--link", action="append", default=[], help="a typed link, as `issue:#301`; repeatable")
  a.add_argument("--runcard", help="the open track card this write runs under")
  k = action.add_parser("link", help="add a link to an owned track")
  k.add_argument("id")
  k.add_argument("link")
  k.add_argument("--runcard", help="the open track card this write runs under")
  o = action.add_parser("origin", help="set the origin of a track, owned or derived; a loop is refused")
  o.add_argument("id")
  o.add_argument("origin_id", metavar="origin_id")
  o.add_argument("--runcard", help="the open track card this write runs under")
  f = action.add_parser("find", help="one line per track an id, a link, a title or its evidence names, whole tokens only")
  f.add_argument("text")
  s = action.add_parser("set", help="set an owned track's status; `done` and `dropped` take --evidence")
  s.add_argument("id")
  s.add_argument("--status", required=True, help="one of " + ", ".join(STATUSES))
  s.add_argument("--evidence", help="the owner's word, stored as `owner: <text>`; required for done and dropped, refused otherwise")
  s.add_argument("--runcard", help="the open track card this write runs under")
  p.set_defaults(run=run, writes=WRITES)


def load(store: core.Store) -> dict:
  """`{"tracks": [<owned track>], "origins": {<derived track id>: <origin id>}}`; a missing file reads as no owned
  tracks, a file that is not a JSON object holding a `tracks` list is a `HandoffError`."""
  path = store.path("tracks", "tracks")
  if not path.is_file():
    return {"tracks": [], "origins": {}}
  try:
    data = json.loads(core.read_text(path))
  except ValueError as error:
    raise core.HandoffError(f"track: {path} is not JSON: {error}") from None
  if not isinstance(data, dict) or not isinstance(data.get("tracks"), list) or not isinstance(data.get("origins") or {}, dict):
    raise core.HandoffError(f"track: {path} is not a JSON object holding a `tracks` list")
  return {"tracks": data["tracks"], "origins": data.get("origins") or {}}


def save(store: core.Store, data: dict) -> None:
  core.atomic_write(store.path("tracks", "tracks"), {"tracks": data["tracks"], "origins": data["origins"]})


def owned(data: dict, tid: str) -> dict:
  """The owned track `tid`, else a `HandoffError`."""
  found = next((t for t in data["tracks"] if t.get("id") == tid), None)
  if not found:
    raise core.HandoffError(f"track: {tid} is not an owned track")
  return found


def check_link(link: str) -> str:
  if not LINK_RE.match(link):
    raise core.HandoffError(f"track: {link!r} is not a link: handoff:<id>, unit:<U>, issue:#<n>, pr:#<n>, spec:<path>, "
                            "commit:<sha>, review:<id> or url:<url>")
  return link


def check_id(data: dict, tid: str) -> str:
  """`tid` as a track id: an owned `T<n>` that exists, or a derived id of the forms `h:<handoff>`, `u:<handoff>/<U>`
  and `r:<handoff>/R<n>`."""
  if OWNED_RE.match(tid):
    owned(data, tid)
  elif not DERIVED_RE.match(tid):
    raise core.HandoffError(f"track: {tid!r} is not a track id: T<n>, h:<handoff>, u:<handoff>/<U> or r:<handoff>/R<n>")
  return tid


def origin_of(data: dict, tid: str):
  """A track's origin: an owned track's `origin`, a derived track's stored edge, else the edge it reads from its handoff
  (a unit's or respec's `h:<handoff>`), None for a handoff or a track with none."""
  if OWNED_RE.match(tid):
    return next((t.get("origin") for t in data["tracks"] if t.get("id") == tid), None)
  if tid in data["origins"]:
    return data["origins"][tid]
  return "h:" + tid[2:].split("/", 1)[0] if tid.startswith(("u:", "r:")) else None


def set_origin(st: core.Store, args) -> int:
  data = load(st)
  child, parent = check_id(data, args.id), check_id(data, args.origin_id)
  seen, here = set(), parent
  while here and here not in seen:  # the origin's own chain up: meeting `child` closes a loop
    if here == child:
      raise core.HandoffError(f"track: origin {parent} for {child} closes a loop: origins form a tree")
    seen.add(here)
    here = origin_of(data, here)
  if OWNED_RE.match(child):
    owned(data, child)["origin"] = parent
  else:
    data["origins"][child] = parent
  save(st, data)
  core.journal(st, f"track origin {child} {parent}")
  print(f"{child} origin {parent}")
  return 0


def add(st: core.Store, args) -> int:
  if args.kind not in KINDS or args.kind in DERIVED_KINDS:
    raise core.HandoffError(f"track: {args.kind!r} is not a kind of an owned track: "
                            + ", ".join(k for k in KINDS if k not in DERIVED_KINDS))
  links = list(dict.fromkeys(check_link(link) for link in args.link))
  data = load(st)
  origin = check_id(data, args.origin) if args.origin else None
  number = 1 + max((int(m.group(1)) for t in data["tracks"] if (m := OWNED_RE.match(str(t.get("id"))))), default=0)
  now = core.now_iso()
  data["tracks"].append({"id": f"T{number}", "title": args.title, "kind": args.kind, "status": "not started",
                         "origin": origin, "links": links, "evidence": None, "opened_at": now, "closed_at": None,
                         "history": [{"at": now, "status": "not started", "by": "track add"}]})
  save(st, data)
  core.journal(st, f"track add T{number} {args.kind}")
  print(f"T{number}")
  return 0


def link(st: core.Store, args) -> int:
  new = check_link(args.link)
  data = load(st)
  track = owned(data, args.id)
  if new not in track["links"]:
    track["links"].append(new)
    save(st, data)
    core.journal(st, f"track link {args.id} {new}")
  print(f"{args.id} links: {', '.join(track['links'])}")
  return 0


def set_status(st: core.Store, args) -> int:
  if args.status not in STATUSES:
    raise core.HandoffError(f"track: {args.status!r} is not a status: " + ", ".join(STATUSES))
  given = (args.evidence or "").strip()
  if args.status in CLOSED and not given:
    raise core.HandoffError(f"track: {args.status} needs --evidence")
  if args.status not in CLOSED and args.evidence is not None:
    raise core.HandoffError(f"track: --evidence belongs to {' and '.join(CLOSED)} alone, not {args.status}")
  data = load(st)
  track = owned(data, args.id)
  now = core.now_iso()
  closed = args.status in CLOSED
  track["status"], track["evidence"], track["closed_at"] = args.status, f"owner: {given}" if closed else None, now if closed else None
  track.setdefault("history", []).append({"at": now, "status": args.status, "by": "track set"})
  save(st, data)
  core.journal(st, f"track set {args.id} {args.status}")
  print(f"{args.id} {args.status}")
  return 0


def words(text) -> list:
  return re.findall(r"\w+", str(text or "").lower())


def matches(track: dict, text: str) -> bool:
  """The whole-token match of `track find`, `text` taken whole: an id or a link exactly (a link also by what follows its
  type, so `#301` names `issue:#301` and never `issue:#3010`, `301` names none), a title or evidence holding `text`'s words
  as a run of whole words, in order, without regard to case, punctuation separating words."""
  if text == track.get("id") or any(text == l or text == l.partition(":")[2] for l in track.get("links") or []):
    return True
  wanted = words(text)
  for field in (track.get("title"), track.get("evidence")):
    have = words(field)
    if wanted and any(have[i:i + len(wanted)] == wanted for i in range(len(have) - len(wanted) + 1)):
      return True
  return False


def line(track: dict) -> str:
  return f"{track.get('status', ''):<11} {track.get('id', ''):<6} {track.get('kind', ''):<9} {track.get('title', '')}"


def find(st: core.Store, args) -> int:
  for track in load(st)["tracks"]:
    if matches(track, args.text):
      print(line(track))
  return 0


def run(args):
  st = core.store(core.git_toplevel(Path.cwd()))
  if args.action in WRITING:
    core.require_runcard(args, SKILLS)
  return {"add": add, "find": find, "link": link, "origin": set_origin, "set": set_status}[args.action](st, args)
