# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# From the elephant-goldfish-model (gsVAM), 2026.
# Modified by SuperEGM (gsVAM), 2026: EGM's `cmd_prepare` as the prepare module, keyed by the dispatch id; the fetched tip is the round's head; `pr_body.md` and `comments.md` beside the diff and the CI file; the App path's builder login (U15); the Astra brief and the lane's word on the `prepared:` line (U17); `r<n>/spec_range.md` at the marker's sha, the brief's range read from it (U20); the review worktree removed by force and its git calls hook-free (U25); `runcards` in its writes, allowed ahead of the Astra brief's instructions render on the card, which U38 adds (U37); `head_launch` of a round, the `recorded_at` comparison of `amendments.md` and the Astra brief's `Amendments` section (U97); the Astra brief ends with the instructions section rendered for role reviewers, lane astra, on the child card (U38); `amendments.md`'s `# Spec corrections` from the head launch's `respecs` (U86); the `prepared:` line prints the full 40-hex head (U101, 1.3 design section 3.4); the Astra brief's `### Fixes` line for a 1.3.1 body (U124, 1.3.1 design section 4.4).

"""superegm prepare: fetch the PR into refs/superegm, add the review worktree, write the diff, CI, PR body and comments."""

import json
import os
import re
import subprocess
from pathlib import Path

import superegm as core
from superegm import body as body_mod, foreman, instructions, launch_builder, review, status
from superegm.launch import app_login, load_launches

WRITES = frozenset(['foreman', 'review', 'runcards'])  # the store kinds this subcommand writes; `runcards` is allowed for the Astra brief's card render, which U38 adds (U37)
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset(['wave'])  # the skills whose card this subcommand accepts
AGED = ("**Deviation", "**Decision D", "**Ruling:**", "**Reply ", "**Seam:**")  # the comment kinds kept regardless of age (section 11; a reply answers a ruling that may be older than the last posted round)
HEADER_RE = re.compile(r"^### (issue|pr) #(\d+) comment (\d+) by (\S+) at (\S+)$")  # comments.md's entry header
FIXES_LINE = ("Scope: a path the PR body's `### Fixes` section declares is not out of Scope, unless it is not product "
              "source (the code the product runs, not what builds, tests, configures, checks or documents it).")


def register(subparsers):
  p = core.add_parser(subparsers, "prepare", "fetch the PR into refs/superegm, add the review worktree, write the diff, CI, PR body and comments")
  p.add_argument("--unit", required=True)
  p.add_argument("--dispatch", required=True, help="the dispatch id `foreman dispatch` printed")
  p.add_argument("--clean", action="store_true", help="at landing only: remove the round's worktree and its refs")
  p.set_defaults(run=run, writes=WRITES)


def run(args):
  try:
    return prepare(args, core.require_runcard(args, SKILLS))
  except review.Refusal as refusal:
    print(refusal)
    return 1


def prepare(args, card):
  plan, st = core.locate(args)
  handoff = core.Handoff(plan, st)
  core.require_frozen_units(handoff)
  state, config, unit = handoff.state, handoff.config, args.unit
  root, repo, base = handoff.repo_root, config["repo"], config["base"]
  remote = state.get("remote") or config["remote"]
  data = core.load_foreman(st, unit)
  entry = review.require_dispatch(unit, data, args.dispatch)
  record = (state.get("units") or {}).get(unit) or {}
  number = (record.get("pr") or {}).get("number")
  if not number:
    raise core.HandoffError(f"{unit} has no watched PR: run `status` first")
  folder = st.path("review", unit, f"pr{number}")
  tree = folder / "worktree"
  if args.clean:
    if tree.exists():
      core.remove_worktree(root, tree, force=True)
    for ref in (f"refs/superegm/pr/{number}", f"refs/superegm/pr-base/{number}"):
      with core.hook_free() as pairs:
        subprocess.run(["git", *pairs, "-C", str(root), "update-ref", "-d", ref], capture_output=True)
    core.run_git(["worktree", "prune"], root, check=False)
    entry["phase"] = "cleaned"
    core.save_foreman(st, unit, data)
    print(f"cleaned {tree}")
    return 0
  pr = core.gh_json(["pr", "view", str(number), "-R", repo, "--json", "number,headRefOid,baseRefName,body"])
  require_base(pr, base)
  url = core.run_git(["remote", "get-url", remote], root)
  if (core.parse_remote_url(url) or "").lower() != repo.lower():
    raise core.HandoffError(f"remote {remote} no longer names {repo} ({url.strip()}): refusing to fetch")
  core.run_git(["fetch", "--no-write-fetch-head", remote, f"+refs/pull/{number}/head:refs/superegm/pr/{number}",
                f"+refs/heads/{base}:refs/superegm/pr-base/{number}"], root)
  head = core.run_git(["rev-parse", f"refs/superegm/pr/{number}"], root).strip()
  merge_base = core.run_git(["merge-base", f"refs/superegm/pr-base/{number}", f"refs/superegm/pr/{number}"], root).strip()
  try:  # the cited range at the marker's sha (spec section 7), before any worktree: no commit holding it refuses
    cited = launch_builder.spec_range_text(root, st, core.unit_file_body(st.path("unit", unit)), f"refs/superegm/pr-base/{number}")
  except core.HandoffError as error:
    raise review.Refusal(str(error)) from None
  if tree.exists():
    if tree.resolve() not in core.registered_worktrees(root):
      raise core.HandoffError(f"{tree} exists but is not a registered worktree: remove it by hand")
    core.remove_worktree(root, tree, force=True)  # the store's worktree: a DoD `Run` line may have left it dirty (U25)
  tree.parent.mkdir(parents=True, exist_ok=True)
  core.run_git(["worktree", "add", "--detach", str(tree), head], root)
  n = entry["round"]
  r = folder / f"r{n}"
  with core.hook_free() as pairs:
    diff = subprocess.run(["git", *pairs, "-C", str(tree), "diff", "--no-ext-diff", "--no-textconv", "--binary", merge_base, "--"],
                          capture_output=True, check=True).stdout
  core.atomic_write(r / "diff", diff)
  core.atomic_write(r / "spec_range.md", cited)
  ci = core.read_ci(repo, head)
  ci["verdict"] = core.ci_verdict(ci)
  core.atomic_write(r / "ci.json", json.dumps(ci, indent=2) + "\n")
  core.atomic_write(r / "pr_body.md", pr.get("body") or "")
  env = config["builder"]["gh_token_env"]
  login = app_login(config) or core.gh(["api", "user", "-q", ".login"], token=os.environ.get(env) if env else None).strip()
  issue = record["number"]
  since = max((e["posted_at"] for e in data["rounds"] if e.get("posted_at")), default=None)
  write_comments(r / "comments.md", (issue, core.gh_pages(f"repos/{repo}/issues/{issue}/comments")),
                 (number, core.gh_pages(f"repos/{repo}/issues/{number}/comments")), since, login)
  # spec section 6.5: the foreman holds this head to an amendment only when the head's launch started after it
  launches = load_launches(st, unit)
  committed = status.head_time(tree)  # the committer time of the head fetched above, checked out at `tree`
  own = [l for l in launches if status.own_commit(l, committed) is not None]
  head_launch = own[-1] if own else None  # the latest launch that started before the head commit; `launch` stays the latest launch
  entry["head_launch"] = head_launch["round"] if head_launch else None
  write_amendments(r / "amendments.md", launch_builder.amendments_for(st, unit, core.unit_file_body(st.path("unit", unit))),
                   head_launch.get("started_at") if head_launch else None,
                   corrections_of(st, unit, contract_launch(launches, head_launch, head)))
  for key in ("dod_runs", "test_delta"):  # an earlier head's gates never stand for this one: `post` refuses until `collect`
    entry.pop(key, None)
  entry.update({"head": head, "phase": "prepared", "merge_base": merge_base, "worktree": str(tree)})
  core.save_foreman(st, unit, data)
  previous = max((e["round"] for e in data["rounds"] if e.get("phase") == "posted"), default=None)
  lane = astra_brief(st, root, unit, r, diff, ci, pr.get("body") or "", previous, args.runcard)
  core.journal(st, f"{unit} round {n} prepared head {head[:7]} under {args.runcard}")
  print(f"prepared: head {head} merge-base {merge_base[:7]} {ci['verdict']} previous {previous or '-'} {lane}")
  return 0


def cut_diff(diff: bytes, limit: int = 400_000) -> str:
  """The diff as text (utf-8, undecodable bytes replaced), cut at `limit` bytes with a closing note."""
  if len(diff) <= limit:
    return diff.decode("utf-8", errors="replace")
  size = f"{limit // 1000} KB" if limit % 1000 == 0 else f"{limit} bytes"
  return diff[:limit].decode("utf-8", errors="replace") + f"\n(diff cut at {size})\n"


def prior_round_text(st, rid, previous) -> str:
  """The last posted round's finding lines, ` -> <disposition>` after Astra's settled ones; `none` before any."""
  rnd = review.load_round(st, rid, previous) if rid and previous else None
  lines = []
  for reviewer, record in ((rnd or {}).get("reviewers") or {}).items():
    for f in record.get("findings") or []:
      line = f"{f['id']} | {f['severity']} | {f['location']} | regression: {f['regression']} | {f['claim']}"
      lines.append(line + (f" -> {f['disposition']}" if reviewer == "astra" and f.get("disposition") else ""))
  return "\n".join(lines) or "none"


def astra_brief(st, root: Path, unit: str, r: Path, diff: bytes, ci: dict, pr_body: str, previous, card: str) -> str:
  """Write `r<n>/astra_brief.md` when the head review's panel seats `astra` and fewer than two runs were
  incomplete, the `# Repository instructions` section for role reviewers, lane astra, last (rendered on `card` through the
  store-once path when none is stored there, so the Astra record copies the manifest the brief carried), and before it,
  for a 1.3.1 body, the one `FIXES_LINE`, outside the fenced sections; return the lane's word for the `prepared:` line: `astra: off | ok <runner> | not installed | stopped`."""
  rid = review.head_review_id(st, unit)
  panel = review.load_review(st, rid) if rid else None
  if not panel or "astra" not in panel["reviewers"]:
    return "astra: off"
  if panel.get("astra_incomplete", 0) >= 2:
    return "astra: stopped"
  body = core.unit_file_body(st.path("unit", unit))
  sections = [("Unit body", body), ("Spec range", core.read_text(r / "spec_range.md")), ("Diff", cut_diff(diff)),
              ("CI", json.dumps(ci, indent=2)), ("PR body", pr_body), ("Comments", core.read_text(r / "comments.md")),
              ("Amendments", core.read_text(r / "amendments.md")), ("Prior round", prior_round_text(st, rid, previous))]
  _, section = instructions.render_stored(st, "reviewers", "astra", card=card, handoff_id=st.handoff_id)
  # a 1.3.1 body's one line of `change-review`'s rule, outside the fenced sections and before the instructions (1.3.1
  # design section 4.4); `collect` applies section 5's filter and its open-unit exclusion
  fixes = (FIXES_LINE + "\n\n") if body_mod.form(body) == "1.3.1" else ""
  core.atomic_write(r / "astra_brief.md", "".join(f"# {name}\n\n````\n{text}\n````\n\n" for name, text in sections) + fixes + section)
  runner = foreman.runner_path()
  return f"astra: ok {runner}" if runner else "astra: not installed"


def contract_launch(launches: list, head_launch, head: str):
  """The launch whose contract this head is reviewed against (spec section 7.6): the latest launch after `head_launch`
  that exited 0 reporting `DONE` or `DONE_WITH_CONCERNS` with its recorded `head` this head (a builder that found the
  head already correct pushes nothing, and `respec.cleared` takes that evidence), else `head_launch` itself."""
  from superegm.respec import CLEARING  # at call time, as `launch_builder` reads `respec`
  after = (head_launch or {}).get("round") or 0
  vouching = [l for l in launches if (l.get("round") or 0) > after and l.get("status") == "exited 0"
              and l.get("head") == head and l.get("builder_status") in CLEARING]
  return vouching[-1] if vouching else head_launch


def corrections_of(st, unit: str, launch) -> list[dict]:
  """Spec section 7.6: exactly the respecs the head's launch record names (`respecs`, read at its prompt preparation),
  each with its comment file's text, so the reviewer holds the contract the builder held; none without that launch. A
  named respec whose comment file is gone refuses the round before `amendments.md` is written: reviewers never get a
  correction section without its correction."""
  out = []
  for rid in (launch or {}).get("respecs") or []:
    comment = st.path("file", f"respec_comment_{unit}_{rid}.md")
    if not comment.is_file():
      raise core.HandoffError(f"respec {rid}: {comment.name} is missing: the launch named it, so the round cannot hold its contract")
    out.append({"id": rid, "text": core.read_text(comment)})
  return out


def write_amendments(path: Path, amendments: list, started, corrections=()) -> None:
  """`r<n>/amendments.md`: each amendment that applies to the unit, marked by whether the head's launch (`started`,
  its `started_at`) began after the amendment's `recorded_at` (`at` for a legacy entry); an earlier head is reviewed against the brief its launch had.
  Then `# Spec corrections`: the respecs that launch's record names, ruling over the original contract (U86)."""
  lines = ["# Amendments", ""] if amendments else ["# Amendments", "", "none"]
  for a in amendments:
    applies = "yes" if started and started > (a.get("recorded_at") or a["at"]) else "no"
    lines += [f"## {a['unit']} {a['name']} · comment {a['comment_id']} at {a['at']}", f"applies to this head: {applies}", "", a["text"], ""]
  if corrections:
    lines += ["", "# Spec corrections", "", "Corrections to the frozen spec this head's launch carried; where one differs from "
              "the unit body or the spec range, the correction rules over the original contract.", ""]
    for c in corrections:
      lines += [f"## {c['id']}", "", c["text"].rstrip("\n"), ""]
  core.atomic_write(path, "\n".join(lines) + "\n")


def require_base(pr: dict, base: str) -> None:
  """A PR not targeting `<base>` is refused before any fetch (spec section 11)."""
  if pr.get("baseRefName") != base:
    raise review.Refusal(f"base: PR #{pr['number']} targets {pr.get('baseRefName')}, not {base}")


def write_comments(path: Path, issue: tuple, pr: tuple, since, login: str) -> None:
  """Line 1 `builder: <login>`, then each comment of `(number, comments)` created after `since` (the latest
  `posted_at`; None keeps everything) or of an aged kind (`**Deviation`, `**Decision D`, `**Ruling:**`): its
  header line, the body and a blank line."""
  lines = [f"builder: {login}"]
  for kind, (number, comments) in (("issue", issue), ("pr", pr)):
    for comment in comments:
      if since and comment["created_at"] <= since and not comment["body"].startswith(AGED):
        continue
      # a body line shaped like a header is indented: a builder's comment never forges another entry
      body = "\n".join(" " + l if HEADER_RE.match(l) else l for l in comment["body"].splitlines())
      lines += [f"### {kind} #{number} comment {comment['id']} by {comment['user']['login']} at {comment['created_at']}",
                body, ""]
  core.atomic_write(path, "\n".join(lines) + "\n")
