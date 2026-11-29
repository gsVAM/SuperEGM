# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U113's owned tracks and the `track` subcommand (1.3 design sections 4.1 and 4.3); U114's
# derived tracks, `all_tracks`, in `list`, `show` and `find`, refused by `set` (1.3 design sections 4.1 and 4.2).

"""superegm track add|set|link|origin|show|list|find: the owned tracks `T<n>` of the store, kept in
`<artifacts_dir>/tracks/tracks.json` (spec sections 4.1 and 4.3). A writing form (add, set, link, origin) holds an
exclusive lock on `tracks/tracks.lock` for its whole run and runs under `--runcard <an open card of the track skill on the
artifact store>`; typed without it, it opens a `track` card of its own once it holds the lock and closes it before releasing
(opening it marks any other open `track` card on `store` interrupted). `show`, `list` and `find` write nothing and open no
card. The derived tracks `h:<handoff>`, `u:<handoff>/<U>` and `r:<handoff>/R<n>` (U114, spec sections 4.1 and 4.2) are
read from handoffs, filed units and respecs by `all_tracks` on every run and never written: `list`, `show` and `find`
show them beside the owned ones, `set` refuses them, the cycle check counts their edges, and `origin` and `add --origin`
refuse a derived id that names nothing in the store."""

import contextlib
import fcntl
import json
import re
from pathlib import Path

import superegm as core
from superegm import runcard

WRITES = frozenset(["tracks", "runcards"])  # the store kinds this subcommand writes
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset(["track"])  # the skills whose card this subcommand accepts
LOCK_NAME = "tracks.lock"  # beside `tracks.json`, under `tracks/`
KINDS = ("release", "handoff", "unit", "respec", "fix", "feature", "redesign", "other")
WRITING = ("add", "link", "origin", "set")  # the actions that write, under a track card; the others read
STATUSES = ("not started", "in progress", "done", "dropped")
CLOSED = ("done", "dropped")  # the statuses that carry evidence
DERIVED_KINDS = ("handoff", "unit", "respec")  # the kinds of the derived tracks, U114's: `add` refuses them
LINK_RE = re.compile(r"^(?:handoff:[A-Za-z0-9._-]+|unit:U\d{2,}|issue:#\d+|pr:#\d+|spec:\S+|commit:[0-9a-f]{7,40}"
                     r"|review:[A-Za-z0-9._-]+|url:\S+)$")  # the typed link strings of spec section 4.1
OWNED_RE = re.compile(r"^T(\d+)$")
DERIVED_RE = re.compile(r"^(?:h:[A-Za-z0-9._-]+|u:[A-Za-z0-9._-]+/U\d+|r:[A-Za-z0-9._-]+/R\d+)$")  # a derived id's form; that it names a row of the store is U114's check


def register(subparsers):
  p = core.add_parser(subparsers, "track", "add, set, link and re-origin the owned tracks; show, list and find every track of the store, owned and derived", runcard=False)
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
  w = action.add_parser("show", help="show a track: its history, its origin chain and its children")
  w.add_argument("id")
  ls = action.add_parser("list", help="one line per track, status first")
  ls.add_argument("--status", help="only the tracks of this status")
  ls.add_argument("--kind", help="only the tracks of this kind")
  ls.add_argument("--open", action="store_true", help="only the tracks neither done nor dropped")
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
  if not isinstance(data, dict) or not isinstance(data.get("tracks"), list):
    raise core.HandoffError(f"track: {path} is not a JSON object holding a `tracks` list")
  origins = data.get("origins", {})
  if not all(isinstance(t, dict) and isinstance(t.get("id"), str) and isinstance(t.get("links", []), list) for t in data["tracks"]):
    raise core.HandoffError(f"track: {path}: every track must be an object with a string `id` and a `links` list")
  if not isinstance(origins, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in origins.items()):
    raise core.HandoffError(f"track: {path}: `origins` must map a track id to a track id")
  return {"tracks": data["tracks"], "origins": origins}


def read_json(path: Path) -> dict:
  """The JSON object a store file holds, {} when there is none; a file that is not JSON is a `HandoffError`."""
  if not path.is_file():
    return {}
  try:
    data = json.loads(core.read_text(path))
  except ValueError as error:
    raise core.HandoffError(f"track: {path} is not JSON: {error}") from None
  return data if isinstance(data, dict) else {}


def day(stamp) -> str:
  """An ISO stamp's `YYYY-MM-DD`."""
  return str(stamp)[:10]


def unit_key(uid: str):
  return (int(m.group(1)) if (m := re.match(r"^U(\d+)$", uid)) else 0, uid)


def approval_history(store: core.Store, hid: str) -> list:
  """The approval entries of the spec handoff `hid` was approved under, in history order, voided ones included; [] when
  no `approvals/*.json` names it."""
  for path in sorted((store.root / "approvals").glob("*.json")):
    entries = core.load_approvals(store, path)
    if any(e.get("handoff_id") == hid for e in entries):
      return entries
  return []


def superseder(entries: list, hid: str):
  """The handoff a later approval of the spec opened, after `hid`'s own last entry; None when none did."""
  last = max((i for i, e in enumerate(entries) if e.get("handoff_id") == hid), default=None)
  if last is None:
    return None
  return next((e["handoff_id"] for e in entries[last + 1:] if e.get("handoff_id") not in (None, hid)), None)


def filed(state: dict) -> list:
  """The handoff's filed units, those `state.json` records an issue number for, in unit order."""
  return sorted((u for u, r in (state.get("units") or {}).items() if isinstance(r, dict) and r.get("number")), key=unit_key)


def landed(state: dict, uid: str):
  """`("merged", <pr record>)` for a unit whose saved pull request records `merged_at`, `("landed", <its units record>)`
  for one `report.unit_view` reads `landed`, else None."""
  from superegm.report import unit_view  # at call time, as the helper's modules import their peers' readers
  record = (state.get("units") or {}).get(uid) or {}
  pr = record.get("pr") or {}
  if pr.get("merged_at"):
    return "merged", pr
  return ("landed", record) if unit_view(state, uid)["landed"] else None


def stopper(by) -> str:
  """Who stopped a unit, as its evidence names them: `judges` for `judges:<panel>`, `superegm` for the helper's own stop,
  else `owner`."""
  by = str(by or "")
  return "judges" if by.startswith("judges:") else "superegm" if by == "superegm" else "owner"


def stop_reason(foreman: dict):
  """A stop's reason: the recorded `reason` of the last `rulings[]` entry whose ruling before ` — ` is `stopped.reason`
  (both stripped, as `decision`'s readers of `rulings[]` compare them; None when that ruling recorded none, whatever its
  text), else `stopped.reason` itself, as a stop written with no ruling (`--posted closed:<n>`) holds it."""
  reason = str(foreman["stopped"].get("reason") or "").strip()
  for entry in reversed(foreman.get("rulings") or []):
    text = str(entry.get("ruling") or "") if isinstance(entry, dict) else ""
    if reason and text.partition(" — ")[0].strip() == reason:
      return entry.get("reason")
  return reason or None


def unit_track(hs: core.Store, state: dict, uid: str, ended, origins: dict) -> dict:
  """The track `u:<handoff>/<U>` of one filed unit, its status the first rule of spec section 4.2 that matches: its pull
  request merged or `report.unit_view` landed, done; a stop or redesign recorded, dropped; its handoff's track done or
  dropped, dropped; an entry in `launches/<U>.json`, in progress; otherwise not started."""
  record = (state.get("units") or {}).get(uid) or {}
  foreman = read_json(hs.path("foreman", uid))
  stopped = foreman.get("stopped") if isinstance(foreman.get("stopped"), dict) else None
  status, evidence = "not started", None
  if hit := landed(state, uid):
    if hit[0] == "merged":
      evidence = f"pr:#{hit[1].get('number')} merged {day(hit[1]['merged_at'])}"
    else:
      confirmed = record.get("landed_confirmed")
      evidence = f"landed, confirmed by the owner {day(confirmed)}" if confirmed else "landed"
    status = "done"
  elif stopped:
    who = stopper(stopped.get("by"))
    status = "dropped"
    if stopped.get("brief"):
      evidence = f"redesign by {who}; brief {stopped['brief']}"
    else:
      evidence = f"stopped by {who}: {stop_reason(foreman) or 'no reason given'}"
  elif ended:
    status, evidence = "dropped", ended
  elif (read_json(hs.path("launches", uid)).get("launches") or []):
    status = "in progress"
  title = ((read_json(hs.path("units")).get("units") or {}).get(uid) or {}).get("title")
  pr = (record.get("pr") or {}).get("number")
  links = [f"unit:{uid}", f"issue:#{record['number']}"] + ([f"pr:#{pr}"] if pr else [])
  tid = f"u:{hs.handoff_id}/{uid}"
  return {"id": tid, "title": f"{uid}: {title}" if title else uid, "kind": "unit", "status": status,
          "origin": origins.get(tid, f"h:{hs.handoff_id}"), "links": links, "evidence": evidence}


RESPEC_FILE = re.compile(r"^(R\d+)\.open\.json$")


def respec_track(hs: core.Store, rid: str, entries: list, ended, origins: dict) -> dict:
  """The track `r:<handoff>/R<n>` of one respec, its status the first rule of spec section 4.2 that matches: an approval
  entry of its handoff names it, done; left out by `respec.open` (its unit stopped, or a later approval superseded its
  handoff) or its handoff's track done or dropped, dropped; otherwise in progress."""
  hid = hs.handoff_id
  approved = next((e for e in reversed(entries) if e.get("handoff_id") == hid and e.get("respec") == rid), None)
  unit = read_json(hs.path("file", "respec", f"{rid}.open.json")).get("unit")
  later = superseder(entries, hid)
  status, evidence = "in progress", None
  if approved:
    status, evidence = "done", f"commit:{str(approved.get('commit') or '')[:7]} approved {approved.get('review')}"
  elif unit and isinstance(read_json(hs.path("foreman", unit)).get("stopped"), dict):
    status, evidence = "dropped", f"withdrawn: {unit} stopped"
  elif later:
    status, evidence = "dropped", f"withdrawn: handoff superseded by {later}"
  elif ended:
    status, evidence = "dropped", ended
  tid = f"r:{hid}/{rid}"
  return {"id": tid, "title": f"{hid}: respec {rid}", "kind": "respec", "status": status,
          "origin": origins.get(tid, f"h:{hid}"), "links": [], "evidence": evidence}


def respecs(hs: core.Store, entries: list) -> list:
  """The respecs of a handoff, in number order: each `respec/R<n>.open.json`, and each its approval entries name."""
  folder = hs.path("file", "respec")
  found = {m.group(1) for p in (folder.iterdir() if folder.is_dir() else ()) if (m := RESPEC_FILE.match(p.name))}
  found |= {e["respec"] for e in entries if e.get("handoff_id") == hs.handoff_id and re.fullmatch(r"R\d+", str(e.get("respec")))}
  return sorted(found, key=lambda r: int(r[1:]))


def handoff_tracks(store: core.Store, row: dict, origins: dict) -> list:
  """The tracks of one handoff row: `h:<handoff>`, then each filed unit's `u:<handoff>/<U>`, then each respec's
  `r:<handoff>/R<n>`."""
  hs = core.handoff_store(store, row["id"])
  state = read_json(hs.path("state"))
  entries = approval_history(store, row["id"])
  h, ended = handoff_track(row, state, entries, origins)
  return ([h] + [unit_track(hs, state, uid, ended, origins) for uid in filed(state)]
          + [respec_track(hs, rid, entries, ended, origins) for rid in respecs(hs, entries)])


def handoff_track(row: dict, state: dict, entries: list, origins: dict) -> tuple:
  """`(track, ended)`: the track `h:<handoff>` of one handoff row, its status the first rule of spec section 4.2 that
  matches: its own latest approval voided and `closed_at` set, dropped; `closed_at` set, done; a later approval of its
  spec opened another handoff and it has no filed unit, dropped; otherwise in progress. `ended` is the evidence of the
  work it ended without (`handoff closed <date> without it`, `handoff superseded by <id>`) when the track is done or
  dropped, else None."""
  hid = row["id"]
  own = [e for e in entries if e.get("handoff_id") == hid]
  closed = row.get("closed_at") or state.get("closed_at")
  units, later = filed(state), superseder(entries, hid)
  status, evidence = "in progress", None
  if own and own[-1].get("voided_by") and closed:
    status, evidence = "dropped", f"approval voided by {own[-1]['voided_by']}; closed {day(closed)}"
  elif closed:
    k = sum(1 for u in units if landed(state, u))
    status, evidence = "done", f"closed {day(closed)}; {k} units landed, {len(units) - k} not"
  elif later and not units:
    status, evidence = "dropped", f"superseded by {later}"
  spec = row.get("spec")
  number = (state.get("tracking") or {}).get("number")
  links = [f"handoff:{hid}"] + ([f"spec:{spec}"] if spec else []) + ([f"issue:#{number}"] if number else [])
  ended = None
  if status in CLOSED:
    ended = f"handoff closed {day(closed)} without it" if closed else f"handoff superseded by {later}"
  tid = f"h:{hid}"
  return {"id": tid, "title": spec or hid, "kind": "handoff", "status": status, "origin": origins.get(tid),
          "links": links, "evidence": evidence}, ended


FIELDS = ("id", "title", "kind", "status", "origin", "links", "evidence")  # what `all_tracks` gives of every track


def all_tracks(store: core.Store) -> list:
  """Every derived and owned track of the store, each `{"id", "title", "kind", "status", "origin", "links", "evidence"}`
  (spec sections 4.1 and 4.2). The derived ones are read on each call and never written: one per handoff,
  `h:<handoff id>`, one per filed unit, `u:<handoff id>/<U>`, and one per respec, `r:<handoff id>/R<n>`, in store order;
  the owned `T<n>` follow, in number order. A store with no `tracks/tracks.json` yields its derived tracks alone; a
  `HandoffError` when `load` raises one."""
  data = load(store)
  derived = [t for row in core.handoffs(store.root) if row.get("id") for t in handoff_tracks(store, row, data["origins"])]
  return derived + [{key: t.get(key) for key in FIELDS} | {"links": t.get("links") or []}
                    for t in sorted(data["tracks"], key=order)]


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


def check_id(tracks: dict, tid: str) -> str:
  """`tid` as a track id of `tracks` (`all_tracks` by id): an owned `T<n>` that exists, or a derived id of the forms
  `h:<handoff>`, `u:<handoff>/<U>` and `r:<handoff>/R<n>` that names a handoff, filed unit or respec of the store."""
  if OWNED_RE.match(tid):
    if tid not in tracks:
      raise core.HandoffError(f"track: {tid} is not an owned track")
  elif not DERIVED_RE.match(tid):
    raise core.HandoffError(f"track: {tid!r} is not a track id: T<n>, h:<handoff>, u:<handoff>/<U> or r:<handoff>/R<n>")
  elif tid not in tracks:
    raise core.HandoffError(f"track: {tid} names no handoff, filed unit or respec of the store")
  return tid


def origin_of(data: dict, tid: str):
  """A track's origin: an owned track's `origin`, a derived track's stored edge, else the edge it reads from its handoff
  (a unit's or respec's `h:<handoff>`), None for a handoff or a track with none."""
  if OWNED_RE.match(tid):
    return next((t.get("origin") for t in data["tracks"] if t.get("id") == tid), None)
  if tid in data["origins"]:
    return data["origins"][tid]
  return "h:" + tid[2:].split("/", 1)[0] if tid.startswith(("u:", "r:")) else None


def tracks_by_id(st: core.Store) -> dict:
  return {t["id"]: t for t in all_tracks(st)}


def set_origin(st: core.Store, args) -> int:
  data, tracks = load(st), tracks_by_id(st)
  child, parent = check_id(tracks, args.id), check_id(tracks, args.origin_id)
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
  origin = check_id(tracks_by_id(st), args.origin) if args.origin else None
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
  if DERIVED_RE.match(args.id):  # spec section 4.2: a derived track's status is read from the store, never set
    raise core.HandoffError(f"track: {args.id} is derived from the store: its status cannot be set by hand")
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
  if text == track.get("id") or any(text in (item, item.partition(":")[2]) for item in track.get("links") or []):
    return True
  wanted = words(text)
  for field in (track.get("title"), track.get("evidence")):
    have = words(field)
    if wanted and any(have[i:i + len(wanted)] == wanted for i in range(len(have) - len(wanted) + 1)):
      return True
  return False


def line(track: dict) -> str:
  """One track as a line, status first: status, id, kind and title, tab-separated."""
  return "\t".join(str(track.get(key, "")) for key in ("status", "id", "kind", "title"))


def order(track: dict) -> int:
  return int(m.group(1)) if (m := OWNED_RE.match(str(track.get("id")))) else 0


def listing(st: core.Store, args) -> int:
  for track in all_tracks(st):
    if (args.status in (None, track.get("status")) and args.kind in (None, track.get("kind"))
        and not (args.open and track.get("status") in CLOSED)):
      print(line(track))
  return 0


def show(st: core.Store, args) -> int:
  data, tracks = load(st), tracks_by_id(st)
  tid = check_id(tracks, args.id)
  track = tracks[tid]
  print(line(track))
  print(f"links: {', '.join(track.get('links') or []) or 'none'}")
  print(f"evidence: {track.get('evidence') or 'none'}")
  record = next((t for t in data["tracks"] if t.get("id") == tid), None)
  if record:  # an owned track's history; a derived track keeps none
    print("history:")
    for entry in record.get("history") or []:
      print(f"  {entry.get('at')}\t{entry.get('status')}\t{entry.get('by')}")
  chain, seen, up = [], {tid}, origin_of(data, tid)
  while up and up not in seen:
    chain.append(up)
    seen.add(up)
    up = origin_of(data, up)
  print("origin chain: " + (" <- ".join(chain) or "none"))
  print("children:")
  for kid in (t for t in tracks.values() if t.get("origin") == tid):
    print("  " + line(kid))
  return 0


def find(st: core.Store, args) -> int:
  for track in all_tracks(st):
    if matches(track, args.text):
      print(line(track))
  return 0


@contextlib.contextmanager
def locked(st: core.Store):
  """An exclusive `flock` on `tracks.lock` beside `tracks.json`, held for the whole run of a writing form (no GitHub call
  runs under it), so two `track add`s cannot take the same `T<n>`."""
  lock = st.path("tracks", "tracks").with_name(LOCK_NAME)
  lock.parent.mkdir(parents=True, exist_ok=True)
  with open(lock, "a+") as handle:
    fcntl.flock(handle, fcntl.LOCK_EX)
    try:
      yield
    finally:
      fcntl.flock(handle, fcntl.LOCK_UN)


def run(args):
  st = core.store(core.git_toplevel(Path.cwd()))
  action = {"add": add, "find": find, "link": link, "list": listing, "origin": set_origin, "set": set_status, "show": show}[args.action]
  if args.action not in WRITING:
    return action(st, args)
  with locked(st):
    own = None if args.runcard else core.open_runcard(st, "track", "store")  # typed without --runcard: a card of its own, once the lock is held
    try:
      args.runcard = args.runcard or own
      card = core.require_runcard(args, SKILLS)
      if card["artifact"] != "store":  # a track card's artifact is the literal `store`: a card on a spec is no card for the store's tracks
        raise core.HandoffError(f"runcard: {args.runcard} is for {card['artifact']}, not store")
      return action(st, args)
    finally:
      if own:
        runcard.close_card(st, own)
