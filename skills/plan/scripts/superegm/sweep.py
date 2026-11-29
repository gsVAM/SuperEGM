# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U116's `sweep candidates` and `sweep record` and the store-level `sweep` kind (1.3 design sections 5.1, 5.3 and 6).

"""superegm sweep candidates|record: the sweep's helper calls (spec section 5.1), run under `--runcard <an open card of
the sweep skill on the artifact store>`. Its files are the store-level `sweep/<sweep id>.json` and the report
`sweep/<sweep id>.md`.

`candidates` reads the repository at `HEAD` alone (`git grep`, `git blame`, `git log`), never the working tree, so an
uncommitted edit shifts no line and blames nothing as not committed. Its one GitHub call is one `gh issue view` per
issue a TODO names, read from the URL's own repository when it names another (keyed `<owner>/<repo>#<n>`, matching no
track); an issue `gh` cannot read is kept, its state `unreadable`. The helper judges nothing: it gathers the evidence
the checker cannot.

`record` stores one batch's checked answers (`<candidate id> | stale|still true|unsure | <evidence>`, one per line) and
its isolation in the sweep file and rewrites `<sweep id>.md` from every answer so far; any bad line refuses the whole
batch, naming every bad line, and nothing is stored (spec section 5.3)."""

import calendar
import json
import posixpath
import re
import subprocess
import time
from pathlib import Path

import superegm as core
from superegm import track

WRITES = frozenset({"sweep"})  # the store kinds this subcommand writes: `sweep/<sweep id>.json` and `.md`
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset(["sweep"])  # the skills whose card this subcommand accepts
MAX = 60  # `--max`'s default
AGE_DAYS = 90  # an unreferenced TODO, or an unapproved spec, older than this is a candidate
MARKS = "TODO|FIXME|XXX"  # whole words, case kept
LEFT_OUT = ("docs/specs/", "tests/")  # the TODO source's top-level folders left out
ISSUE_RE = re.compile(r"(?<![\w/&#])#(\d+)\b")
URL_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/(?:issues|pull)/(\d+)\b")
UNIT_REF_RE = re.compile(r"(?<![\w])(U\d+)(?![\w])")
SWEEP_ID_RE = re.compile(r"^(\d{8})-(\d+)$")


def register(subparsers):
  p = core.add_parser(subparsers, "sweep", "gather the sweep's candidates at HEAD; record a batch of checked answers", runcard=False)
  action = p.add_subparsers(dest="action", required=True)
  c = action.add_parser("candidates", help="write sweep/<sweep id>.json with the TODO, spec and rules-file candidates; print the id")
  c.add_argument("--max", type=int, default=MAX, help=f"keep the oldest <n> candidates (default {MAX})")
  c.add_argument("--runcard", help="the open sweep card on the artifact store this write runs under")
  r = action.add_parser("record", help="store one batch's checked answers and its isolation; rewrite sweep/<sweep id>.md")
  r.add_argument("--sweep", required=True, help="the sweep id, <YYYYMMDD>-<n>")
  r.add_argument("--answers", required=True, help="a file of lines `<candidate id> | stale|still true|unsure | <evidence>`")
  r.add_argument("--isolation", required=True, help="the batch's isolation: clean or exposed:<what>")
  r.add_argument("--runcard", help="the open sweep card on the artifact store this write runs under")
  p.set_defaults(run=run, writes=WRITES)


def git(root: Path, args) -> str:
  """A hook-free git read; '' when git refuses (no match, a path absent at `HEAD`). Bytes that are not UTF-8 (a binary
  spec, a Latin-1 TODO line) are replaced rather than ending the sweep."""
  with core.hook_free() as pairs:
    done = subprocess.run(["git", *pairs, *args], cwd=str(root), capture_output=True)
  return done.stdout.decode("utf-8", errors="replace") if done.returncode == 0 else ""


def today() -> str:
  return time.strftime("%Y-%m-%d", time.gmtime(core.NOW()))


def age(date: str) -> int:
  """Whole days from `date` (`YYYY-MM-DD`) to today, UTC."""
  seconds = calendar.timegm(time.strptime(today(), "%Y-%m-%d")) - calendar.timegm(time.strptime(date, "%Y-%m-%d"))
  return int(seconds // 86400)


class Reader:
  """The per-run reads at `HEAD`, each made once: a line's blame, a file's log, an issue's state."""

  def __init__(self, root: Path, repo: str | None):
    self.root, self.repo = root, repo or ""
    self.logs, self.states, self.files, self.known = {}, {}, None, None

  def tracked(self) -> list:
    """Every file tracked at `HEAD`, in path order."""
    if self.files is None:
      out = git(self.root, ["ls-tree", "-r", "-z", "--name-only", "HEAD"])
      self.files = sorted(name for name in out.split("\0") if name)
    return self.files

  def last_commit(self, rel: str):
    """`(seconds, {"date", "commit"})` of the last commit to change `rel` at `HEAD`, from its author time; None for none."""
    found = re.fullmatch(r"([0-9a-f]{40,64}) (\d+)", git(self.root, ["log", "-n", "1", "--format=%H %at", "HEAD", "--", rel]).strip())
    if not found:
      return None
    seconds = int(found.group(2))
    return seconds, {"date": time.strftime("%Y-%m-%d", time.gmtime(seconds)), "commit": found.group(1)[:7]}

  def text(self, rel: str) -> str:
    return git(self.root, ["cat-file", "blob", f"HEAD:{rel}"])

  def first_line(self, rel: str) -> str:
    return self.text(rel).split("\n", 1)[0]

  def names(self) -> set:
    """Every file and directory tracked at `HEAD`, repository-relative."""
    if self.known is None:
      self.known = set()
      for rel in self.tracked():
        parts = rel.split("/")
        self.known.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    return self.known

  def spans(self, text: str) -> dict:
    """`{<path>: <names something tracked>}` for each path-shaped backticked span of `text` (`span_path`)."""
    names = self.names()
    top = {name for name in names if "/" not in name}
    found = {}
    for match in core.SPAN_RE.finditer(text):
      path = span_path(match.group(2), top)
      if path is not None:
        found[path] = path in names
    return found

  def refs(self, text: str, tracks: list) -> tuple:
    """`(issues, matched, named)`: the state of each issue `text` names, the tracks its issues and units match, and
    whether it names any issue or unit at all."""
    issues, texts = references(text, self.repo)
    states = {key: self.state(there, key.rsplit("#", 1)[1]) for key, there in issues.items()}
    return states, matching(tracks, texts), bool(issues or texts)

  def blame(self, rel: str, line: int):
    """`(seconds, {"date", "commit"})` of `rel`'s line at `HEAD`, from its author time; None when git gives none."""
    out = git(self.root, ["blame", "--porcelain", "-L", f"{line},{line}", "HEAD", "--", rel])
    head = out.split("\n", 1)[0].split(" ")
    stamp = re.search(r"^author-time (\d+)$", out, re.M)
    if not stamp or not re.fullmatch(r"[0-9a-f]{40,64}", head[0]):
      return None
    seconds = int(stamp.group(1))
    return seconds, {"date": time.strftime("%Y-%m-%d", time.gmtime(seconds)), "commit": head[0][:7]}

  def log(self, rel: str) -> list:
    if rel not in self.logs:
      out = git(self.root, ["log", "-n", "5", "--format=%h %ad %s", "HEAD", "--", rel])
      self.logs[rel] = [row for row in out.splitlines() if row.strip()]
    return self.logs[rel]

  def state(self, repo: str, number: str) -> str:
    """The issue or pull request's state as `gh issue view` gives it, `unreadable` when it cannot be read."""
    key = (repo.lower(), number)
    if key not in self.states:
      try:
        data = core.gh_json(["issue", "view", number, "-R", repo, "--json", "state"])
        self.states[key] = str(data["state"]) if isinstance(data, dict) and data.get("state") else "unreadable"
      except (core.GhError, ValueError):
        self.states[key] = "unreadable"
    return self.states[key]


def references(text: str, repo: str) -> tuple:
  """`(issues, texts)`: the issue keys a line names in order (`#<n>` in `repo`, `<owner>/<repo>#<n>` in another), each with
  the repository it is read from, and the link texts a track is matched by (`issue:#<n>` and `pr:#<n>` of `repo`,
  `unit:U<n>`), so a title or evidence merely holding the number is no match."""
  issues, texts = {}, []
  for owner, name, number in URL_RE.findall(text):
    there = f"{owner}/{name}"
    key = f"#{number}" if there.lower() == repo.lower() else f"{there}#{number}"
    issues.setdefault(key, there)
  for number in ISSUE_RE.findall(URL_RE.sub(" ", text)):
    issues.setdefault(f"#{number}", repo)
  texts += [f"{kind}:{key}" for key in issues if key.startswith("#") for kind in ("issue", "pr")]
  texts += [f"unit:{uid}" for uid in dict.fromkeys(UNIT_REF_RE.findall(text))]
  return issues, texts


def matching(tracks: list, texts: list) -> list:
  """`[{"id", "status"}]` of each track one of `texts` names (`track.matches`), in store order, once each."""
  return [{"id": t["id"], "status": t.get("status")} for t in tracks if any(track.matches(t, text) for text in texts)]


def evidence(reader: Reader, rel: str, blamed: dict, issues=None, tracks=None, spans=None) -> dict:
  return {"blame": blamed, "log": reader.log(rel), "issues": issues or {}, "tracks": tracks or [], "spans": spans or {}}


def todo_candidates(reader: Reader, tracks: list) -> list:
  """`(seconds, candidate)` of every `TODO`, `FIXME` and `XXX` line in a file tracked at `HEAD`, `docs/specs/` and
  `tests/` left out: a line naming an issue or a unit always, any other only when blamed more than 90 days ago."""
  out = git(reader.root, ["grep", "-n", "-I", "-z", "-w", "-E", MARKS, "HEAD", "--"])
  found = []
  for raw in out.split("\n"):
    parts = raw.split("\0")
    if len(parts) < 3 or not parts[1].isdigit():
      continue
    rel, number, text = parts[0].removeprefix("HEAD:"), int(parts[1]), "\0".join(parts[2:])
    if rel.startswith(LEFT_OUT):
      continue
    blamed = reader.blame(rel, number)
    if blamed is None:
      continue
    states, matched, named = reader.refs(text, tracks)
    if not named and age(blamed[1]["date"]) <= AGE_DAYS:
      continue
    found.append((blamed[0], {"source": "todo", "file": rel, "line": number, "text": text,
                              "evidence": evidence(reader, rel, blamed[1], states, matched, reader.spans(text))}))
  return found


def spec_candidates(reader: Reader, st: core.Store, tracks: list) -> list:
  """`(seconds, candidate)` of every file tracked under `docs/specs/` at `HEAD` that has no approval entry and was last
  changed more than 90 days ago, or whose latest approval is voided; its line 1, dated by its last commit."""
  found = []
  for rel in (f for f in reader.tracked() if f.startswith("docs/specs/")):
    last = reader.last_commit(rel)
    if last is None:
      continue
    entries = core.load_approvals(st, rel)
    if not (entries[-1].get("voided_by") if entries else age(last[1]["date"]) > AGE_DAYS):
      continue
    texts = list(dict.fromkeys(f"handoff:{e['handoff_id']}" for e in entries if e.get("handoff_id"))) + [f"spec:{rel}"]
    found.append((last[0], {"source": "spec", "file": rel, "line": 1, "text": reader.first_line(rel),
                            "evidence": evidence(reader, rel, last[1], tracks=matching(tracks, texts))}))
  return found


RULES_NAMES = ("claude.md", "agents.md", "gemini.md")  # at any depth, without regard to case


def rules_files(reader: Reader) -> list:
  """The rules files tracked at `HEAD`, in path order: every `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` at any depth, any
  case; every `.claude/**/*.md`; and the files of the `instructions` committed at `HEAD` (a `dir` entry's `*.md`)."""
  from superegm import instructions  # at call time, as the helper's modules import their peers' readers
  wanted = set()
  for item in instructions.head_list(reader.root):  # a path spelled `./x` or `x/` names the tracked `x`
    if "file" in item:
      wanted.add(posixpath.normpath(item["file"]))
    else:
      folder = posixpath.normpath(item["dir"])
      wanted.update(f for f in reader.tracked() if f.startswith(folder + "/") and f.endswith(".md"))
  return [f for f in reader.tracked()
          if f.rsplit("/", 1)[-1].lower() in RULES_NAMES or (f.startswith(".claude/") and f.endswith(".md")) or f in wanted]


SUFFIX_RE = re.compile(r"(?:::[^/]+|:\d+(?:-\d+)?)$")  # a `::<name>`, `:<line>` or `:<a>-<b>` suffix


def span_path(span: str, top: set):
  """The path a backticked span is checked as, or None when it is not path-shaped: the span cut at its first space, its
  `:<line>`, `:<a>-<b>` or `::<name>` suffix removed, holding a `/` and none of `<`, `>`, `*` and `{`, and starting with
  the name of a top-level tracked file or directory (`top`). URLs, home and absolute paths, refs, `owner/repo` names,
  commands and bare file names are therefore none. The path is resolved from the repository root (`./` and `../`
  folded, a trailing `/` dropped); one that climbs out of the root is none."""
  path = SUFFIX_RE.sub("", span.split(" ", 1)[0])
  if "/" not in path or any(c in path for c in "<>*{") or path.split("/", 1)[0] not in top:
    return None
  path = posixpath.normpath(path)
  return None if path == ".." or path.startswith("../") else path


def rules_candidates(reader: Reader, tracks: list) -> list:
  """`(seconds, candidate)` of every rules-file line holding a backticked path-shaped span that names nothing tracked at
  `HEAD`; its evidence's `spans` says, for each path-shaped span of the line, whether it names something tracked, beside
  the states and tracks of the issues and units it names."""
  found = []
  for rel in rules_files(reader):
    for number, text in enumerate(reader.text(rel).split("\n"), 1):
      spans = reader.spans(text)
      if not spans or all(spans.values()):
        continue
      blamed = reader.blame(rel, number)
      if blamed is None:
        continue
      states, matched, _ = reader.refs(text, tracks)
      found.append((blamed[0], {"source": "rules", "file": rel, "line": number, "text": text,
                                "evidence": evidence(reader, rel, blamed[1], states, matched, spans)}))
  return found


def next_id(st: core.Store) -> str:
  """`<YYYYMMDD>-<n>`: today's date and one more than the highest `n` of today's sweep files."""
  day = today().replace("-", "")
  folder = st.root / "sweep"
  taken = [int(m.group(2)) for p in (folder.glob(f"{day}-*.json") if folder.is_dir() else ())
           if (m := SWEEP_ID_RE.match(p.stem)) and m.group(1) == day]
  return f"{day}-{max(taken, default=0) + 1}"


def candidates(st: core.Store, args) -> int:
  if args.max < 1:
    raise core.HandoffError(f"sweep: --max {args.max} must be at least 1")
  root = core.git_toplevel(Path.cwd())
  reader = Reader(root, (st.config or {}).get("repo"))
  tracks = track.all_tracks(st)
  found = todo_candidates(reader, tracks) + spec_candidates(reader, st, tracks) + rules_candidates(reader, tracks)
  found.sort(key=lambda pair: (pair[0], pair[1]["file"], pair[1]["line"]))
  kept = [{"id": f"c{n}", **c} for n, (_, c) in enumerate(found[:args.max], 1)]
  sid = next_id(st)
  core.atomic_write(st.path("sweep", sid), {"candidates": kept, "answers": {}, "batches": []})
  print(sid)
  print(f"{len(kept)} candidates")
  print(f"cut to --max {args.max}: {len(kept)} of {len(found)} found")
  return 0


VERDICTS = ("stale", "still true", "unsure")
ISOLATION_RE = re.compile(r"^(?:clean|exposed:\S.*)$")


def load_sweep(st: core.Store, sid: str) -> dict:
  if not SWEEP_ID_RE.match(sid):
    raise core.HandoffError(f"sweep: {sid!r} is not a sweep id: <YYYYMMDD>-<n>")
  path = st.path("sweep", sid)
  if not path.is_file():
    raise core.HandoffError(f"sweep: no sweep {sid} in this store")
  try:
    data = json.loads(core.read_text(path))
  except ValueError as error:
    raise core.HandoffError(f"sweep: {path} is not JSON: {error}") from None
  if not isinstance(data, dict) or not isinstance(data.get("candidates"), list):
    raise core.HandoffError(f"sweep: {path} is not a JSON object holding a `candidates` list")
  return data


def parse_batch(text: str, data: dict, sid: str) -> tuple:
  """`(answers, bad)`: each good line's `(candidate id, verdict, evidence)` in order, and each bad line with its reason.
  Blank lines are skipped; every other line is split on its first two ` | `, its verdict one of `VERDICTS`, its evidence
  not empty and its candidate one of the sweep's with no answer yet, recorded or earlier in the batch."""
  known = {c.get("id") for c in data["candidates"]}
  taken = set(data.get("answers") or {})
  answers, bad = [], []
  for number, raw in enumerate(text.splitlines(), 1):
    if not raw.strip():
      continue
    parts = raw.split(" | ", 2)
    reason = None
    if len(parts) < 3:
      reason = "not `<candidate id> | stale|still true|unsure | <evidence>`"
    elif parts[1] not in VERDICTS:
      reason = f"{parts[1]!r} is not one of {', '.join(VERDICTS)}"
    elif not parts[2].strip():
      reason = "its evidence is empty"
    elif parts[0].strip() not in known:
      reason = f"{parts[0].strip()} is not a candidate of {sid}"
    elif parts[0].strip() in taken:
      reason = f"{parts[0].strip()} already has an answer"
    if reason:
      bad.append(f"line {number}: {raw.strip()} ({reason})")
      continue
    taken.add(parts[0].strip())
    answers.append((parts[0].strip(), parts[1], parts[2].strip()))
  return answers, bad


def cell(value) -> str:
  """A Markdown table cell: one line, its pipes escaped."""
  return " ".join(str(value).split()).replace("|", "\\|")


def report(sid: str, data: dict) -> str:
  """The sweep's report from everything recorded so far: one row per candidate, `unanswered` when it has no answer."""
  answers = data.get("answers") or {}
  rows = [f"# Sweep {sid}", "", f"{len(answers)} of {len(data['candidates'])} candidates answered, "
          f"{len(data.get('batches') or [])} batches recorded.", "",
          "| id | file | line | verdict | evidence |", "| --- | --- | --- | --- | --- |"]
  for c in data["candidates"]:
    answer = answers.get(c.get("id")) or {}
    rows.append(f"| {cell(c.get('id'))} | {cell(c.get('file'))} | {cell(c.get('line'))} | "
                f"{cell(answer.get('verdict', 'unanswered'))} | {cell(answer.get('evidence', ''))} |")
  return "\n".join(rows) + "\n"


def record(st: core.Store, args) -> int:
  if not ISOLATION_RE.match(args.isolation):
    raise core.HandoffError(f"sweep: --isolation {args.isolation!r} is not clean or exposed:<what>")
  data = load_sweep(st, args.sweep)
  try:
    text = core.read_text(Path(args.answers).expanduser())
  except (OSError, UnicodeDecodeError) as error:
    raise core.HandoffError(f"sweep: cannot read --answers {args.answers}: {error}") from None
  answers, bad = parse_batch(text, data, args.sweep)
  if bad:
    raise core.HandoffError(f"sweep: the batch is refused, nothing recorded; {len(bad)} bad lines:\n  " + "\n  ".join(bad))
  if not answers:
    raise core.HandoffError(f"sweep: {args.answers} holds no answer")
  batches = list(data.get("batches") or [])
  stored = dict(data.get("answers") or {})
  for cid, verdict, said in answers:
    stored[cid] = {"verdict": verdict, "evidence": said, "batch": len(batches)}
  batches.append({"isolation": args.isolation})
  data = {**data, "answers": stored, "batches": batches}
  core.atomic_write(st.path("sweep", args.sweep), data)
  core.atomic_write(st.path("sweep", f"{args.sweep}.md"), report(args.sweep, data))
  print(f"{args.sweep}: batch {len(batches) - 1} recorded, {len(answers)} answers; "
        f"{len(stored)} of {len(data['candidates'])} candidates answered")
  return 0


def run(args):
  st = core.store(core.git_toplevel(Path.cwd()))
  card = core.require_runcard(args, SKILLS)
  if card["artifact"] != "store":  # a sweep card's artifact is the literal `store`
    raise core.HandoffError(f"runcard: {args.runcard} is for {card['artifact']}, not store")
  return {"candidates": candidates, "record": record}[args.action](st, args)
