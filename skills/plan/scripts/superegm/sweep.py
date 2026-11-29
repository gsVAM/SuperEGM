# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U116's `sweep candidates` and `sweep record` and the store-level `sweep` kind (1.3 design sections 5.1, 5.3 and 6).

"""superegm sweep candidates|record: the sweep's helper calls (spec section 5.1), run under `--runcard <an open card of
the sweep skill on the artifact store>`. Its files are the store-level `sweep/<sweep id>.json` and the report
`sweep/<sweep id>.md`.

`candidates` reads the repository at `HEAD` alone (`git grep`, `git blame`, `git log`), never the working tree, so an
uncommitted edit shifts no line and blames nothing as not committed. Its one GitHub call is one `gh issue view` per
issue a TODO names, read from the URL's own repository when it names another (keyed `<owner>/<repo>#<n>`, matching no
track); an issue `gh` cannot read is kept, its state `unreadable`. The helper judges nothing: it gathers the evidence
the checker cannot."""

import calendar
import json
import re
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
  p.set_defaults(run=run, writes=WRITES)


def git(root: Path, args) -> str:
  """A hook-free git read; '' when git refuses (no match, a path absent at `HEAD`)."""
  return core.run_git(args, root, check=False)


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
    self.logs, self.states, self.files = {}, {}, None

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
    found = set()
    for rel in self.tracked():
      parts = rel.split("/")
      found.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    return found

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
  the repository it is read from, and the texts a track is matched by (`#<n>` of `repo`, `U<n>`)."""
  issues, texts = {}, []
  for owner, name, number in URL_RE.findall(text):
    there = f"{owner}/{name}"
    key = f"#{number}" if there.lower() == repo.lower() else f"{there}#{number}"
    issues.setdefault(key, there)
  for number in ISSUE_RE.findall(URL_RE.sub(" ", text)):
    issues.setdefault(f"#{number}", repo)
  texts += [key for key in issues if key.startswith("#")]
  texts += list(dict.fromkeys(UNIT_REF_RE.findall(text)))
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
    issues, texts = references(text, reader.repo)
    if not issues and not texts and age(blamed[1]["date"]) <= AGE_DAYS:
      continue
    states = {key: reader.state(there, key.rsplit("#", 1)[1]) for key, there in issues.items()}
    found.append((blamed[0], {"source": "todo", "file": rel, "line": number, "text": text,
                              "evidence": evidence(reader, rel, blamed[1], states, matching(tracks, texts))}))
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
    texts = list(dict.fromkeys(f"handoff:{e['handoff_id']}" for e in entries if e.get("handoff_id"))) + [rel]
    found.append((last[0], {"source": "spec", "file": rel, "line": 1, "text": reader.first_line(rel),
                            "evidence": evidence(reader, rel, last[1], tracks=matching(tracks, texts))}))
  return found


RULES_NAMES = ("claude.md", "agents.md", "gemini.md")  # at any depth, without regard to case


def rules_files(reader: Reader) -> list:
  """The rules files tracked at `HEAD`, in path order: every `CLAUDE.md`, `AGENTS.md` and `GEMINI.md` at any depth, any
  case; every `.claude/**/*.md`; and the files of the `instructions` committed at `HEAD` (a `dir` entry's `*.md`)."""
  from superegm import instructions  # at call time, as the helper's modules import their peers' readers
  wanted = set()
  for item in instructions.head_list(reader.root):
    if "file" in item:
      wanted.add(item["file"])
    else:
      wanted.update(f for f in reader.tracked() if f.startswith(item["dir"].rstrip("/") + "/") and f.endswith(".md"))
  return [f for f in reader.tracked()
          if f.rsplit("/", 1)[-1].lower() in RULES_NAMES or (f.startswith(".claude/") and f.endswith(".md")) or f in wanted]


SUFFIX_RE = re.compile(r"(?:::[^/]+|:\d+(?:-\d+)?)$")  # a `::<name>`, `:<line>` or `:<a>-<b>` suffix


def span_path(span: str, top: set):
  """The path a backticked span is checked as, or None when it is not path-shaped: the span cut at its first space, its
  `:<line>`, `:<a>-<b>` or `::<name>` suffix removed, holding a `/` and none of `<`, `>`, `*` and `{`, and starting with
  the name of a top-level tracked file or directory (`top`). URLs, home and absolute paths, refs, `owner/repo` names,
  commands and bare file names are therefore none."""
  path = SUFFIX_RE.sub("", span.split(" ", 1)[0])
  if "/" not in path or any(c in path for c in "<>*{") or path.split("/", 1)[0] not in top:
    return None
  return path


def rules_candidates(reader: Reader) -> list:
  """`(seconds, candidate)` of every rules-file line holding a backticked path-shaped span that names nothing tracked at
  `HEAD`; its evidence's `spans` says, for each path-shaped span of the line, whether it names something tracked."""
  names, found = reader.names(), []
  top = {name for name in names if "/" not in name}
  for rel in rules_files(reader):
    for number, text in enumerate(reader.text(rel).split("\n"), 1):
      spans = {}
      for match in core.SPAN_RE.finditer(text):
        path = span_path(match.group(2), top)
        if path is not None:
          spans[path] = path.rstrip("/") in names
      if not spans or all(spans.values()):
        continue
      blamed = reader.blame(rel, number)
      if blamed is None:
        continue
      found.append((blamed[0], {"source": "rules", "file": rel, "line": number, "text": text,
                                "evidence": evidence(reader, rel, blamed[1], spans=spans)}))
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
  found = todo_candidates(reader, tracks) + spec_candidates(reader, st, tracks) + rules_candidates(reader)
  found.sort(key=lambda pair: (pair[0], pair[1]["file"], pair[1]["line"]))
  kept = [{"id": f"c{n}", **c} for n, (_, c) in enumerate(found[:args.max], 1)]
  sid = next_id(st)
  core.atomic_write(st.path("sweep", sid), {"candidates": kept, "answers": {}, "batches": []})
  print(sid)
  print(f"{len(kept)} candidates")
  print(f"cut to --max {args.max}: {len(kept)} of {len(found)} found")
  return 0


def run(args):
  st = core.store(core.git_toplevel(Path.cwd()))
  card = core.require_runcard(args, SKILLS)
  if card["artifact"] != "store":  # a sweep card's artifact is the literal `store`
    raise core.HandoffError(f"runcard: {args.runcard} is for {card['artifact']}, not store")
  return {"candidates": candidates}[args.action](st, args)
