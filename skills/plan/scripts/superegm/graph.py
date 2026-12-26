# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by the elephant-goldfish-model Astra fork (gsVAM), 2026.
# Modified by SuperEGM (gsVAM), 2026: the section 9.1 unit schema and issue body; the handoff id comes from the approval record; the plan is copied into the store; the optional `Issue` field checked against the spec's `## Units` section (U13); every escalated pair needs a `## Units` row or a blocking decision (U16); `filed_elsewhere[]`, an older handoff frozen, one store of many handoffs (U20); the body's `· Tier:` (U33); the `width:` line (U29); `merge_after`, `merges after` and `merges before` for a handoff whose approval carries `rounds` (U61); `rendered_under` and the Design range carried through each later line map, the `Corrected:` row recorded as `corrected` by `graph` alone (U90); U121's 1.3.1 unit form, a `Behaviours` section and `BODY_TEMPLATE_BEHAVIOURS` (1.3.1 design sections 3.1 and 3.2).

"""superegm graph: parse the plan under its approval; write the store's plan copy,
units, unit files and bodies."""

import json
import re
from pathlib import Path

import superegm as core
from superegm import respec, review
from superegm.approve_spec import units_section

WRITES = frozenset(['bodies', 'plan', 'state', 'unit', 'units'])  # the store kinds this subcommand writes
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)
SKILLS = frozenset(['plan', 'review-plan'])  # the skills whose card this subcommand accepts (D1 (a): a re-render between review-plan rounds)

DECIDE_RE = re.compile(r"^- (D\d+) (.+?) options: (.+?); owner: (.+?); default: \((\w)\); blocking: (yes|no)"
                       r"(?:; answer: \((\w)\))?$")
GLOBAL_RE = re.compile(r"^## Global constraints[ \t]*\n(.*?)(?=^## |\Z)", re.S | re.M)
INTERFACE_RE = re.compile(r"^- (?:Consumes: .+ \(U\d{2,}\)|Produces: .+)$")
FIXED_DOD_1 = "The test for each Step was committed before its implementation (checked by superegm tdd-order)"
DOD_ITEM_RE = re.compile(r"^(?:Run `[^`]+` — .+|Exists `[^`]+`|CI green on the head)$")
OPTION_RE = re.compile(r"^\((\w)\) .+$")
MARKER_LINE = "<!-- superegm:handoff={{handoff_id}} unit={{unit_id}} spec={{spec_sha256}} -->"
BODY_TEMPLATE = MARKER_LINE + """
# {{unit_id}} — {{title}}
Spec: `{{spec}}` @ {{sha7}} · `{{design}}`

## Objective
{{objective}}

## Interfaces
{{interfaces}}

## Definition of done
{{dod}}

## Global constraints
{{global_constraints}}

## Review focus (this unit)
{{review_focus}}

## Steps
{{steps}}

## Decide before build
{{decisions}}

## Scope, order and risk
Scope: {{scope}} · Blocked by: {{blocked_by}} · Shared files: {{shared}} · Risk: {{risk}} · Size: {{size}} · Tier: {{tier}}
Branch: `{{branch}}` · Part of #{{tracking}}
"""
PLACEHOLDERS = sorted(set(re.findall(r"\{\{\w+\}\}", BODY_TEMPLATE)))
FIXED_DOD_1_BEHAVIOURS = "Every behaviour is pinned by a test that fails on the base and passes on the head (checked by the foreman)"
BODY_TEMPLATE_BEHAVIOURS = BODY_TEMPLATE.replace("""## Review focus (this unit)
{{review_focus}}

## Steps
{{steps}}
""", """## Behaviours
{{behaviours}}
""")
PLACEHOLDERS_BEHAVIOURS = sorted(set(re.findall(r"\{\{\w+\}\}", BODY_TEMPLATE_BEHAVIOURS)))
FORM_HEADINGS = ("Review focus (this unit)", "Steps", "Behaviours")  # the plan headings that tell a unit's form
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def register(subparsers):
  p = core.add_parser(subparsers, "graph", "parse the plan under its approval; write the store's plan copy, units and bodies")
  p.set_defaults(run=run, writes=WRITES)


def check_template(template: str, forms=frozenset({"1.3.0"})) -> None:
  """A body template starts with the marker line and uses every placeholder of each form of the units it renders:
  a 1.3.0 unit's are `BODY_TEMPLATE`'s, a 1.3.1 unit's `BODY_TEMPLATE_BEHAVIOURS`' (spec section 3.2)."""
  if (template.splitlines() or [""])[0] != MARKER_LINE:
    raise core.HandoffError(f"issue template must start with the marker line `{MARKER_LINE}`")
  needed = (set(PLACEHOLDERS) if "1.3.0" in forms else set()) | (set(PLACEHOLDERS_BEHAVIOURS) if "1.3.1" in forms else set())
  if not forms:  # every unit filed: none renders through the template, only the placeholders both forms share are checked
    needed = set(PLACEHOLDERS) & set(PLACEHOLDERS_BEHAVIOURS)
  missing = sorted(name for name in needed if name not in template)
  if missing:
    raise core.HandoffError(f"issue template lacks {', '.join(missing)}")


def unit_headings(lines: list, i: int) -> list:
  """`(name, line index)` of each form heading (`Review focus (this unit)`, `Steps`, `Behaviours`) standing alone on a
  line from `i` to the end of the unit (the next unit, a `## ` heading, a generated block or the end), outside code fences."""
  found, fence = [], None
  for j in range(i, len(lines)):
    line = lines[j]
    if fence is None and (core.UNIT_RE.match(line) or line.startswith("## ") or line.strip() in (core.GEN_START, core.GEN_END)):
      break
    mark = FENCE_RE.match(line)
    if fence is not None:
      # a closing fence is the fence characters alone: a line such as "```markdown" inside the fence is its content
      if mark and mark.group(1)[0] == fence[0] and len(mark.group(1)) >= len(fence) and not line[mark.end():].strip():
        fence = None
    elif mark:
      fence = mark.group(1)
    elif line.strip() in FORM_HEADINGS:  # `_heading`'s reading: leading whitespace allowed, as in 1.3
      found.append((line.strip(), j))
  return found


class Unit(core.Unit):

  def __init__(self, uid, title, line):
    super().__init__(uid, title, line)
    self.interfaces = []     # the raw `- Consumes: …` / `- Produces: …` lines
    self.review_focus = []   # the raw `- U<nn>: …` lines
    self.steps = ""          # the Steps text, verbatim
    self.behaviours = ""     # the Behaviours text, verbatim (a 1.3.1 unit's)
    self.form = "1.3.0"      # "1.3.1" for a unit with a `Behaviours` section, else "1.3.0"
    self.decide = []         # the raw `Decide before build` lines
    self.corrected = []      # the `Corrected:` row's respec ids (U90)

  def to_json(self, wave, preds, merge_after=()):
    return {**super().to_json(wave, preds, merge_after), "interfaces": self.interfaces, "review_focus": self.review_focus}


class Plan(core.Plan):
  """EGM's plan with the section 9.1 blocks after each unit's table and the
  `## Global constraints` H2."""

  def __init__(self, path: Path):
    super().__init__(path)
    match = GLOBAL_RE.search(self.text)
    if not match:
      raise core.HandoffError(f"{self.path}: no `## Global constraints` section")
    self.global_constraints = [l.rstrip() for l in match.group(1).splitlines() if l.strip()]

  def _heading(self, lines, i, uid, name):
    while i < len(lines) and not lines[i].strip():
      i += 1
    if i >= len(lines) or lines[i].strip() != name:
      self._fail(min(i, len(lines) - 1), f"{uid}: expected `{name}`")
    return i + 1

  def _parse_unit(self, lines, i):
    match = core.UNIT_RE.match(lines[i])
    uid, title = match.group(1), match.group(2)
    if uid in self.units:
      self._fail(i, f"duplicate unit {uid}")
    unit = Unit(uid, title, i + 1)
    i += 1
    if i + 1 >= len(lines) or lines[i].strip() != "| Field | Value |" or lines[i + 1].strip() != "| --- | --- |":
      self._fail(i, f"{uid}: expected the `| Field | Value |` table")
    i += 2
    fields = {}
    while i < len(lines) and lines[i].startswith("|"):
      row = re.match(r"^\| ([^|]+?) \| (.*?) \|$", lines[i])
      if not row:
        self._fail(i, f"{uid}: malformed table row")
      fields[row.group(1)] = (row.group(2).strip(), i)
      i += 1
    for name in core.FIELDS:
      if name not in fields:
        self._fail(unit.line - 1, f"{uid}: missing field `{name}`")
    unknown = set(fields) - set(core.FIELDS) - set(core.OPTIONAL_FIELDS)
    if unknown:
      self._fail(unit.line - 1, f"{uid}: unknown fields {sorted(unknown)}")
    self._parse_fields(unit, fields)
    if "Corrected" in fields:  # the one optional row naming the respecs the section was rewritten from (U90)
      value, at = fields["Corrected"]
      if not re.fullmatch(r"R\d+(?:, R\d+)*", value):
        self._fail(at, f"{uid}: Corrected names respec ids `R<n>[, R<m>…]`, not '{value}'")
      unit.corrected = value.split(", ")
    i = self._heading(lines, i, uid, "Interfaces")
    while i < len(lines) and lines[i].startswith("- "):
      if not INTERFACE_RE.match(lines[i].rstrip()):
        self._fail(i, f"{uid}: interfaces line must read `- Consumes: <name> (U<nn>)` or `- Produces: <name>`")
      unit.interfaces.append(lines[i].rstrip())
      i += 1
    i = self._heading(lines, i, uid, "Definition of done")
    present = unit_headings(lines, i)  # the unit's form headings, the whole unit through, outside code fences
    names = [name for name, _ in present]
    if "Behaviours" in names and len(set(names)) > 1:
      other = "Steps" if "Steps" in names else "Review focus (this unit)"
      self._fail(next(j for name, j in present if name == "Behaviours"),
                 f"{uid}: a `{other}` section and a `Behaviours` section: a unit holds one")
    if not names:
      self._fail(i, f"{uid}: neither a `Steps` nor a `Behaviours` section")
    unit.form = "1.3.1" if "Behaviours" in names else "1.3.0"
    fixed = FIXED_DOD_1_BEHAVIOURS if unit.form == "1.3.1" else FIXED_DOD_1
    while i < len(lines) and core.DOD_RE.match(lines[i]):
      number, item = int(core.DOD_RE.match(lines[i]).group(1)), core.DOD_RE.match(lines[i]).group(2).strip()
      if number != len(unit.dod) + 1:
        self._fail(i, f"{uid}: definition-of-done items must be numbered 1, 2, …")
      if number == 1 and item != fixed:
        self._fail(i, f"{uid}: definition-of-done item 1 must read `{fixed}`")
      if number > 1 and not DOD_ITEM_RE.match(item):
        self._fail(i, f"{uid}: definition-of-done item {number} is not `Run `, `Exists ` or `CI green on the head`")
      unit.dod.append(item)
      i += 1
    if len(unit.dod) < 2:
      self._fail(i, f"{uid}: definition of done needs item 1 and a `Run`, `Exists` or CI item")
    if unit.form == "1.3.1":
      i = self._heading(lines, i, uid, "Behaviours")
      start = i
      while i < len(lines) and lines[i] != "Decide before build" and not core.UNIT_RE.match(lines[i]) \
          and not lines[i].startswith("## "):
        i += 1
      unit.behaviours = "\n".join(lines[start:i]).strip("\n")
      if not unit.behaviours:
        self._fail(start, f"{uid}: empty Behaviours")
    else:
      i = self._heading(lines, i, uid, "Review focus (this unit)")
      while i < len(lines) and lines[i].startswith("- "):
        unit.review_focus.append(lines[i].rstrip())
        i += 1
      if "Steps" not in names:
        self._fail(i, f"{uid}: neither a `Steps` nor a `Behaviours` section")
      i = self._heading(lines, i, uid, "Steps")
      start = i
      while i < len(lines) and lines[i] != "Decide before build" and not core.UNIT_RE.match(lines[i]) \
          and not lines[i].startswith("## "):
        i += 1
      unit.steps = "\n".join(lines[start:i]).strip("\n")
      if not unit.steps:
        self._fail(start, f"{uid}: empty Steps")
    i = self._heading(lines, i, uid, "Decide before build")
    while i < len(lines) and lines[i].startswith("- "):
      unit.decide.append(lines[i].rstrip())
      if lines[i].strip() != "- none":
        decide = DECIDE_RE.match(lines[i])
        if not decide:
          self._fail(i, f"{uid}: decide-before-build item must read `- D<n> <question> options: (a) <option>; "
                        "(b) <option>[; …]; owner: <owner>; default: (a); blocking: yes|no`")
        did, options, default, answer = decide.group(1), decide.group(3).split("; "), decide.group(5), decide.group(7)
        ids = [OPTION_RE.match(o).group(1) if OPTION_RE.match(o) else
               self._fail(i, f"{uid}: decide-before-build item {did} option `{o}` must read `(a) <option>`")
               for o in options]
        if len(options) < 2:
          self._fail(i, f"{uid}: decide-before-build item {did} needs two or more options")
        if default not in ids:
          self._fail(i, f"{uid}: decide-before-build item {did} default ({default}) is not one of its options")
        if answer and answer not in ids:
          self._fail(i, f"{uid}: decide-before-build item {did} answer ({answer}) is not one of its options")
        unit.decisions.append({"id": did, "question": decide.group(2), "options": options, "owner": decide.group(4),
                               "default": f"({decide.group(5)})", "blocking": decide.group(6) == "yes",
                               "answer": f"({decide.group(7)})" if decide.group(7) else None, "line": i + 1})
      i += 1
    self._check_decision_ids(unit)
    self.units[uid] = unit
    self.order.append(uid)
    return i


def filed_in(store: core.Store, spec: Path) -> dict:
  """`{unit: handoff id}` of the units the spec's other handoffs (every id its approval history names but
  the store's own) file in their `state.json`, each read in its own place (a legacy handoff's at the root)."""
  filed = {}
  for hid in dict.fromkeys(e.get("handoff_id") for e in core.load_approvals(store, spec)):
    path = core.handoff_store(store, hid).path("state") if hid and hid != store.handoff_id else None
    if path and path.is_file():
      for uid, record in (json.loads(core.read_text(path)).get("units") or {}).items():
        if (record or {}).get("number"):
          filed.setdefault(uid, hid)
  return filed


def filed_elsewhere(store: core.Store, spec: Path) -> list:
  """The units filed in another handoff of the spec (the plan's `Landed:` rows, `handoff_units.json`'s
  `filed_elsewhere[]`)."""
  return sorted(filed_in(store, spec))


class Handoff(core.Handoff):
  """EGM's handoff under an approval record: the handoff id and the spec sha
  are the approval's, the plan file is never written."""

  def __init__(self, plan_path: Path, store: core.Store, state: dict) -> None:
    self.plan_path = Path(plan_path).resolve()
    self.store, self.artifact_dir = store, store.root
    self.plan = Plan(self.plan_path)
    design = Path(self.plan.design).expanduser()
    if not design.is_absolute():
      design = self.plan_path.parent / design
    if not design.is_file():  # a Design line written in a worktree since removed: read under this checkout
      design = core.here(design)
    if not design.is_file():
      raise core.HandoffError(f"graph: design file {design} does not exist")
    self.design_path = design.resolve()
    self.design_sha = core.sha256_file(self.design_path)
    self.repo_root = core.git_toplevel(self.design_path)
    # The handoff's own approval: the last entry carrying the resolved handoff's id, else (no handoff resolved, or
    # a legacy store's) the history's last; an older handoff's spec may stand at a later link of the chain (spec
    # section 7). A 1.2 handoff no entry of this spec names is another spec's: refused, never rebound.
    entries = core.load_approvals(store, self.design_path)
    own = [i for i, e in enumerate(entries) if store.handoff_id and e.get("handoff_id") == store.handoff_id]
    if store.handoff_id and not store.legacy and entries and not own:
      raise core.HandoffError(f"graph: {store.handoff_id} is not a handoff of {self.design_path.name}")
    own = own or ([len(entries) - 1] if entries else [])
    approval = entries[own[-1]] if own else None
    later = {e["sha256"] for e in entries[own[-1] + 1:]} if own else set()
    if not approval or approval.get("voided_by") or (approval["sha256"] != self.design_sha and self.design_sha not in later):
      raise core.HandoffError(f"graph: no approval matches {self.design_path.name} at its current sha256 "
                              f"{self.design_sha[:12]}: run /superegm:review-spec (approve-spec) first")
    self.handoff_id, self.spec_sha = approval["handoff_id"], approval["sha256"]
    self.design_commit = approval.get("commit") or ""
    # U90: each unit's `rendered_under`, how many of the handoff's entries existed when its section's text was
    # written (a unit new to `handoff_units.json` now; a record without the key, from a graph before U90, the last
    # entry whose sha256 is the record's `design.sha256`, else 1), kept until a `Corrected:` row records a new
    # respec; its Design range is carried from there through each later line map.
    self.entries = respec.entries_of(store, self.handoff_id, self.design_path) or [approval]
    applied = {e["respec"] for e in self.entries if e.get("kind") == "respec" and e.get("respec")}
    for uid, unit in self.plan.units.items():
      unknown = [r for r in unit.corrected if r not in applied]
      if unknown:
        raise core.HandoffError(f"graph: {uid}: Corrected names {', '.join(unknown)}, "
                                f"no applied respec of handoff {self.handoff_id}")
    prior = json.loads(core.read_text(store.path("units"))) if store.path("units").is_file() else {}
    self.prior_units = (prior.get("units") or {}) if prior.get("handoff_id") == self.handoff_id else {}
    graphed = ((prior.get("design") or {}).get("sha256")) if self.prior_units else None
    legacy = max((i + 1 for i, e in enumerate(self.entries) if graphed and e.get("sha256") == graphed), default=1)
    self.rendered_under = {uid: (self.prior_units[uid].get("rendered_under") or legacy) if uid in self.prior_units
                           else len(self.entries) for uid in self.plan.units}
    self._spans = None
    spec_text = core.read_text(self.design_path)
    named = units_section(spec_text)
    for uid, unit in self.plan.units.items():
      if unit.issue is not None and not re.search(rf"#{unit.issue}(?!\d)", named):
        raise core.HandoffError(f"graph: {uid}: Issue #{unit.issue} is not named in the spec's `## Units` section")
    self.escalated = approval.get("escalated") or []  # the pairs `scan` holds to the judges in leavemealone-mode
    for pair in self.escalated:
      if pair in named:
        continue
      rid, fid = pair.split(":", 1)
      claims = [f["claim"] for n in review.round_numbers(store, rid)
                for f in review.findings_of(review.load_round(store, rid, n)) if f["id"] == fid]
      if not claims:
        raise core.HandoffError(f"graph: {pair}: no such finding in the store")
      if not any(d["blocking"] and pair in d["question"] and claims[0] in d["question"]
                 for unit in self.plan.units.values() for d in unit.decisions):
        raise core.HandoffError(f"graph: {pair} needs a `## Units` row or a `blocking: yes` D<n> line naming it "
                                "with the finding's claim verbatim")
    self.design_title = next((l[2:].strip() for l in spec_text.splitlines() if l.startswith("# ")), self.design_path.stem)
    self.config = core.load_config(self.repo_root)
    self.template = self.config["_template"] if self.config["issue_template"] else None  # None: the built-in template of each unit's form
    if self.template:  # the built-in templates hold their own forms' placeholders; a filed unit renders from its unit file, not the template
      filed = {uid for uid, record in (state.get("units") or {}).items() if (record or {}).get("number")}
      check_template(self.template, {u.form for uid, u in self.plan.units.items() if uid not in filed})
    self.graph = core.Graph(self.plan, approval)
    self.state = state
    store.handoff_id = self.handoff_id
    elsewhere = filed_in(store, self.design_path)
    for uid in self.plan.units:
      if uid in elsewhere:
        raise core.HandoffError(f"graph: {uid} is filed in {elsewhere[uid]}: no section for it")
    self.filed_elsewhere = sorted(elsewhere)
    self.check_labels()
    self.check_frozen()

  def filed(self, uid: str):
    """The unit's issue number once filed, else None."""
    return ((self.state.get("units") or {}).get(uid) or {}).get("number")

  def check_frozen(self) -> None:
    """A filed unit's section in the plan file equals the stored handoff_plan.md's (spec section 7)."""
    stored_path = self.store.path("plan")
    stored = Plan(stored_path) if stored_path.is_file() else None
    for uid, record in (self.state.get("units") or {}).items():
      if not record.get("number"):
        continue
      if stored is None or uid not in stored.units or uid not in self.plan.units \
          or core.unit_section_text(self.plan, uid) != core.unit_section_text(stored, uid):
        raise core.HandoffError(f"graph: {uid} is filed (#{record['number']}) and its section differs "
                                "from the stored handoff_plan.md")

  def design_span(self, uid: str) -> tuple[int, int]:
    """The unit's Design range at the latest approval: the plan text's, read under `rendered_under` and carried
    through the line map of each later pair of approved texts by U85's `respec.history` and `respec.carried_spans`
    (the plan file is never rewritten); `history` refuses an approval no commit holds."""
    if self._spans is None:
      records = {u: {"design_range": {"start": unit.design_range[1], "end": unit.design_range[2]},
                     "rendered_under": self.rendered_under[u]}
                 for u, unit in self.plan.units.items() if self.filed(u) is None}
      if any(r["rendered_under"] < len(self.entries) for r in records.values()):
        _, entries, _, maps = respec.history(self.store, self.handoff_id, self.repo_root)
        self._spans = respec.carried_spans(records, entries, maps)
      else:  # every section written under the latest approval: nothing to carry
        self._spans = {u: (r["design_range"]["start"], r["design_range"]["end"]) for u, r in records.items()}
    return self._spans[uid]

  def render_unit(self, uid: str) -> str:
    if self.filed(uid) is not None:
      return core.unit_file_body(self.unit_file(uid)) + "\n"
    unit = self.plan.units[uid]
    start, end = self.design_span(uid)
    merges = "merges " if self.graph.parallel else ""  # U61: with `rounds` the order is a merge order
    behaviours = unit.form == "1.3.1"
    shared = "; ".join(f"`{path}`: " + ", ".join(f"{merges}after {self.ref(o)}" if k == "after"
                                                 else f"{merges}before {self.forward_ref(o)}"
                                                 for k, o in orders) for path, orders in unit.shared)
    values = {
        "handoff_id": self.handoff_id, "unit_id": uid, "title": unit.title, "spec_sha256": self.spec_sha,
        "sha7": self.spec_sha[:7], "spec": self.design_path.relative_to(self.repo_root).as_posix(),
        "design": f"{unit.design_range[0]}:{start}-{end} ({unit.design_range[3]})",
        "objective": unit.objective, "interfaces": "\n".join(unit.interfaces) or "- none",
        "dod": "\n".join(f"{n}. {item}" for n, item in enumerate(unit.dod, 1)),
        "global_constraints": "\n".join(self.plan.global_constraints),
        "review_focus": "" if behaviours else "\n".join(unit.review_focus), "steps": "" if behaviours else unit.steps,
        "behaviours": unit.behaviours if behaviours else "",  # in a template serving both forms the other form's placeholders render empty
        "decisions": "\n".join(unit.decide),
        "scope": ", ".join(f"`{p}` ({a})" for p, a in unit.scope),
        "blocked_by": ", ".join(self.ref(b) for b in unit.blockers) or "none", "shared": shared or "none",
        "risk": f"{unit.risk[0]}: {unit.risk[1]}", "size": unit.size, "tier": unit.tier, "branch": self.branch(uid), "tracking": "<tracking>",
    }
    template = self.template or (BODY_TEMPLATE_BEHAVIOURS if behaviours else BODY_TEMPLATE)
    return core.substitute(template, values)

  def bodies_text(self):
    parts = [f"## {item[1]}\n\nTitle: {item[2]}\nLabels: {', '.join(item[3])}\n\n````markdown\n{item[4]}````\n"
             for item in self.writes() if item[0] == "issue"]
    return "# Rendered issue bodies (creation order)\n\n" + "\n".join(parts)

  def unit_file_text(self, uid):
    return (f"{core.unit_section_text(self.plan, uid)}\n\n## Issue body as posted\n\n"
            f"````markdown\n{self.render_unit(uid)}````\n")

  def write_graph_files(self, record: bool = False) -> None:
    """`record` is `graph`'s own run: it alone records each section's `Corrected:` respecs as `corrected` (clearing
    their `replan:` marks, `respec.marks`) and moves a unit naming a new one to `rendered_under` the latest entry; any
    other render (`decide`) keeps what the last `graph` recorded (U90)."""
    g = self.graph
    corrected = {u: list((self.prior_units.get(u) or {}).get("corrected") or []) for u in g.order}
    if record:
      for u in g.order:
        if set(self.plan.units[u].corrected) - set(corrected[u]):  # the section rewritten in the new coordinates
          self.rendered_under[u] = len(self.entries)
          self._spans = None
        corrected[u] = list(self.plan.units[u].corrected)
    hashes = {uid: core.sha256_text(self.render_unit(uid)) for uid in g.order}
    core.atomic_write(self.store.path("plan"), self.plan.text)
    units = {u: {**self.plan.units[u].to_json(g.wave[u], g.preds[u], g.merge_after[u]), "body_sha256": hashes[u],
                 "rendered_under": self.rendered_under[u], "corrected": corrected[u]}
             for u in g.order}
    data = {"handoff_id": self.handoff_id, "repo": self.config["repo"],
            "design": {"path": str(self.design_path), "sha256": self.design_sha,
                       "commit": self.design_commit, "title": self.design_title},
            "order": g.order, "waves": {str(w): us for w, us in sorted(g.waves.items())},
            "critical_path": g.critical_path,
            "edges": [{"from": a, "to": b, "kind": k} for a, b, k in g.edges],
            "units": units, "filed_elsewhere": self.filed_elsewhere}
    core.atomic_write(self.store.path("units"), data)
    for uid in g.order:
      if self.filed(uid) is None:
        core.atomic_write(self.unit_file(uid), self.unit_file_text(uid))
    core.atomic_write(self.store.path("bodies"), self.bodies_text())
    self.state.update({"handoff_id": self.handoff_id, "repo": self.config["repo"],
                       "remote": self.config["remote"], "repo_root": str(self.repo_root),
                       "plan": str(self.plan_path),
                       "design": {"path": str(self.design_path), "sha256": self.design_sha,
                                  "commit": self.design_commit}})
    records = self.state.setdefault("units", {})
    for uid in g.order:
      records.setdefault(uid, {})["body_sha256"] = hashes[uid]
    core.save_state(self.artifact_dir, self.state)
    core.journal(self.store, f"graph {self.handoff_id}: {len(g.order)} units, {len(g.waves)} waves")


def width_line(units: dict) -> str:
  """The `width:` line over `handoff_units.json` (spec section 9.1, amendment 9): every maximal shared-file chain
  of three or more units, `<path>: U<a> > U<b> > … > U<n> (after U<b>)`, paths sorted, the chains of one path in
  the first-seen order of their units; a `before` edge is the same link read from the other side."""
  units = units.get("units") or {}
  seen = {uid: i for i, uid in enumerate(units)}
  links = {}  # path -> {unit: [the units after it]}
  for uid, unit in units.items():
    for item in unit.get("shared") or []:
      nexts = links.setdefault(item["path"], {})
      for order in item.get("order") or []:
        a, b = (order["unit"], uid) if order["kind"] == "after" else (uid, order["unit"])
        if b not in nexts.setdefault(a, []):
          nexts[a].append(b)
  key = lambda chain: [seen.get(u, len(seen)) for u in chain]
  entries = []
  for path in sorted(links):
    nexts = links[path]
    later = {b for bs in nexts.values() for b in bs}
    chains = []

    def walk(chain):
      ahead = [b for b in nexts.get(chain[-1], []) if b not in chain]
      if not ahead:
        chains.append(chain)
      for b in ahead:
        walk(chain + [b])

    for start in sorted((a for a in nexts if a not in later), key=lambda u: seen.get(u, len(seen))):
      walk([start])
    entries += [f"{path}: {' > '.join(c)} (after {c[1]})" for c in sorted(chains, key=key) if len(c) > 2]
  return "width: chains " + "; ".join(entries) if entries else "width: none"


def load(store: core.Store, plan) -> Handoff:
  """The handoff of `--plan`, or of the plan `state.json` recorded."""
  if plan is None:
    plan = core.load_state(store.root).get("plan")
    if not plan:
      raise core.HandoffError("graph: no plan recorded: pass --plan on the first graph")
  plan = Path(plan).expanduser().resolve()
  if not plan.is_file():
    raise core.HandoffError(f"graph: plan {plan} does not exist")
  return Handoff(plan, store, core.load_state(store.root))


def run(args):
  st = core.store(core.git_toplevel(Path.cwd()))
  try:  # an older handoff is frozen (spec section 7)
    core.require_latest_handoff(st)
  except core.HandoffError as error:
    raise core.HandoffError(f"graph: {error}") from None
  handoff = load(st, args.plan)
  # The card is on the spec the plan names: `require_runcard` reads it from `design`.
  args.design = str(handoff.design_path)
  core.require_runcard(args, SKILLS)
  handoff.write_graph_files(record=True)
  g = handoff.graph
  print(f"handoff {handoff.handoff_id} on {handoff.config['repo']}: {len(g.order)} units, {len(g.waves)} waves")
  for wave in sorted(g.waves):
    print(f"wave {wave}: {', '.join(g.waves[wave])}")
  print(width_line(json.loads(handoff.store.path("units").read_text(encoding="utf-8"))))
  print("critical path: " + " -> ".join(g.critical_path))
  print(f"wrote handoff_plan.md, handoff_units.json, {len(g.order)} unit_*.md, handoff_bodies.md in {handoff.artifact_dir}")
  return 0
