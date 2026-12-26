# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by the elephant-goldfish-model Astra fork (gsVAM), 2026.
# Modified by SuperEGM (gsVAM), 2026: the section 9.1 body rules, one named rule per line, over the graph module's bodies; amendment 9's warning values (U29); 1.2.1-pre.1 P3's line cites (section 6.5); the `units` limits registered, validated and refused over, and the bytes warning dropped (U42); the ruler check reads the decision's mode, else the frozen, else `config.mode` (U43); `names_of` strips backticks, the one reader of an interface name (U96); an unfiled unit measured at its carried Design range (U90); U121's `behaviour` rule and the form of a body (1.3.1 design section 3.2).

"""superegm scan: the body rules of spec section 9.1, one `<rule>: <unit>: <line>` per problem.
The one exception is a `units:` line, a `units.*` config value out of range: it names no unit (spec section 6)."""

import re
from pathlib import Path

import superegm as core
from superegm import graph
from superegm.orient import TEST_RE

WRITES = frozenset(['file'])  # the store kinds this subcommand writes: the derived `plan/scan/<unit>.json`
CONFIG_DEFAULTS = {"units": {"max_body_kb": 25, "max_files": 10, "max_steps": 16}}  # its own config key (spec section 6)
INIT_STEP, DOCTOR_CHECKS = "", None  # no init line or doctor line of its own (U32)
UNIT_LIMIT_RANGE = {"max_body_kb": (1, 48), "max_files": (8, None), "max_steps": (1, None)}  # each limit's valid range
scan_text, BODY_LIMIT = core.scan_text, core.BODY_LIMIT  # the one raw-text scan, the package's
WARN = {"steps": (10, "10"), "fenced_share": (0.40, "0.40")}  # limit, as printed
FENCE_LINE = re.compile(r"^\s*`{3,}")
NAME_RE = re.compile(r"^[A-Za-z_][\w.]*")
CHECKBOX_RE = re.compile(r"^\s*- \[[ xX]\]")
CITE_RE = re.compile(r"(?<![\w./-])([\w./-]*\w\.[A-Za-z]\w*):\d+")  # a `path:<line>` code cite
SCOPE_CITES = 10  # more cites than this into the unit's own Scope paths warns (spec section 6.5)
FOCUS_RE = re.compile(r"^- (U\d{2,}): .+; pinned by `([^`]+)`$")
BEHAVIOUR_LINE_RE = re.compile(r"^- B(\d+): (\S.*)$")
NONE_LINE_RE = re.compile(r"^- none: \S.*$")
BEHAVIOUR_CITE_RE = re.compile(r"^(.*?)\s*\(§[^)\s][^)]*\)$")  # the line's end: its citation, the text before it in group 1
SITUATION_OUTCOME_RE = re.compile(r"\S.* — \S")
PLACEHOLDERS = ("TBD", "handle edge cases", "add appropriate validation", "write tests for the above")


def register(subparsers):
  p = core.add_parser(subparsers, "scan", "the section 9.1 body rules, one named rule per line", runcard=False)
  p.add_argument("--comment", help="scan this comment file instead of the bodies")
  p.set_defaults(run=run, writes=WRITES)


def names_of(item: str) -> list:
  """What an interface item is matched on: a store line's key paths, a
  subcommand's words, else the leading identifier; backticks are stripped before matching."""
  item = item.replace("`", "").strip()
  if " key " in item:
    keys = item.split(" key ", 1)[1].split(" (", 1)[0]
    return [k.strip() for k in keys.split(", ")]
  if item.startswith("superegm "):
    words = ["superegm"]
    for word in item.split()[1:]:
      if word[0] in "-<[→;":
        break
      words.append(word)
    return [" ".join(words)]
  match = NAME_RE.match(item)
  return [match.group(0)] if match else []


def produced(handoff) -> dict:
  """Unit id -> the names its Produces lines define."""
  return {unit.id: {n for line in unit.interfaces if line.startswith("- Produces: ") for n in names_of(line[12:])}
          for unit in handoff.plan.units.values()}


def blockers_of(handoff, uid: str) -> set:
  """The unit's direct and transitive `Blocked by`."""
  seen, todo = set(), list(handoff.plan.units[uid].blockers)
  while todo:
    other = todo.pop()
    if other not in seen and other in handoff.plan.units:
      seen.add(other)
      todo += handoff.plan.units[other].blockers
  return seen


def rule_checkbox(uid, body, handoff):
  return [f"checkbox: {uid}: {line.strip()}" for line in body.splitlines() if CHECKBOX_RE.match(line)]


def rule_placeholder(uid, body, handoff):
  return [f"placeholder: {uid}: {line.strip()}" for line in body.splitlines() if any(p in line for p in PLACEHOLDERS)]


def rule_consumes_undefined(uid, body, handoff):
  every = set().union(*produced(handoff).values())
  return [f"consumes-undefined: {uid}: {name} ({unit})" for name, unit in core.body.consumes(body)
          if any(n not in every for n in names_of(name))]


def rule_consumes_producer(uid, body, handoff):
  made, chain = produced(handoff), blockers_of(handoff, uid)
  every = set().union(*made.values())
  return [f"consumes-producer: {uid}: {name} ({unit})" for name, unit in core.body.consumes(body)
          if all(n in every for n in names_of(name))
          and (unit not in chain or any(n not in made.get(unit, ()) for n in names_of(name)))]


def rule_global_constraints(uid, body, handoff):
  lines = core.body.sections(body).get("Global constraints", [])
  return [] if any(l.strip() for l in lines) else [f"global-constraints: {uid}: no global constraints in the body"]


def rule_review_focus(uid, body, handoff):
  lines = core.body.sections(body).get("Review focus (this unit)", [])
  return [] if any(l.startswith("- ") for l in lines) else [f"review-focus: {uid}: no review-focus line in the body"]


def rule_review_focus_test(uid, body, handoff):
  problems = []
  for line in core.body.sections(body).get("Review focus (this unit)", []):
    match = FOCUS_RE.match(line.rstrip())
    if not line.strip():
      continue
    owner = handoff.plan.units.get(match.group(1)) if match else None
    commands = core.body.run_commands(handoff.render_unit(owner.id)) if owner else []
    if not match or not any(match.group(2).split("[", 1)[0] in c for c in commands):
      problems.append(f"review-focus-test: {uid}: {line.strip()}")
  return problems


def rule_step_group(uid, body, handoff):
  paths = core.body.step_paths(body)
  problems = [f"step-group: {uid}: Step {n} lacks a test path or an implementation path" for n, t, i in paths if not t or not i]
  runs = sum(1 for _, kind, _ in core.body.dod_items(body) if kind == "run")
  if len(core.body.run_commands(body)) < len(paths) + runs:
    problems.append(f"step-group: {uid}: a Step has no command")
  return problems


def rule_step_scope(uid, body, handoff):
  scope = [p for p, _ in handoff.plan.units[uid].scope]
  under = lambda path: any(path == s or path.startswith(s.rstrip("/") + "/") for s in scope)
  return [f"step-scope: {uid}: Step {n}: `{p}` is not under a Scope path"
          for n, t, i in core.body.step_paths(body) for p in (t, i) if p and not under(p)]


def rule_interface_cite(uid, body, handoff):
  """A consumer would bind to a line that moves (spec section 6.5)."""
  return [f"interface-cite: {uid}: {line.strip()}" for line in core.body.sections(body).get("Interfaces", [])
          if line.startswith(("- Consumes: ", "- Produces: ")) and CITE_RE.search(line)]


def rule_form(uid, body, handoff):
  """The rendered body reads as its plan unit's form (spec section 3.2): a template that puts `{{behaviours}}` under another heading does not."""
  read, planned = core.body.form(body), handoff.plan.units[uid].form
  return [] if read == planned else [f"form: {uid}: the body reads as {read} but the unit is {planned}"]


def rule_behaviour(uid, body, handoff):
  """A 1.3.1 unit's `Behaviours` lines (spec section 3.2): `- B<n>: <situation> — <outcome> (§<section>)`, numbered from B1
  with no gap, no `none` line beside a `B<n>` line; a `B<n>` line needs a DoD `Run` item and a test file in the unit's Scope.
  The lines are the body's, as `body.behaviours` reads them, unstripped; a body that does not read 1.3.1 (the `form` rule's
  refusal) has the unit's own lines checked, so a unit of only malformed lines is still told what is malformed."""
  unit = handoff.plan.units[uid]
  if unit.form != "1.3.1":
    return []
  lines = core.body.sections(body).get("Behaviours", []) if core.body.form(body) == "1.3.1" else unit.behaviours.splitlines()
  problems, numbered, nones = [], 0, 0
  for line in (l.rstrip() for l in lines if l.strip()):
    match = BEHAVIOUR_LINE_RE.match(line)
    if match:
      numbered += 1
      cited = BEHAVIOUR_CITE_RE.match(match.group(2))
      if int(match.group(1)) != numbered:
        problems.append(f"behaviour: {uid}: id out of sequence, expected B{numbered}: {line}")
      if not cited:
        problems.append(f"behaviour: {uid}: no (§…) citation at the end of the line: {line}")
      elif not SITUATION_OUTCOME_RE.search(cited.group(1)):
        problems.append(f"behaviour: {uid}: malformed, a situation and an outcome apart by ` — ` before the citation: {line}")
    elif NONE_LINE_RE.match(line):
      nones += 1
    else:
      problems.append(f"behaviour: {uid}: malformed, expected `- B<n>: <input or situation> — <expected outcome> (§<spec section>)`: {line}")
  if nones and numbered:
    problems.append(f"behaviour: {uid}: a `none` line beside a `B<n>` line")
  if nones > 1:
    problems.append(f"behaviour: {uid}: more than one `none` line")
  if numbered:
    if not any(kind == "run" for _, kind, _ in core.body.dod_items(body)):
      problems.append(f"behaviour: {uid}: a `B<n>` line but no DoD `Run` item")
    files = [p for p, _ in unit.scope if "." in p.split("/")[-1]]  # a path reads as a file when its last segment holds a `.`
    if not any(TEST_RE.search(p) for p in files):
      problems.append(f"behaviour: {uid}: a `B<n>` line but no test file in Scope")
  return problems


def rule_decision_blocking(uid, body, handoff):
  answered = handoff.state.get("decisions") or {}
  problems = [f"decision-blocking: {uid}: {d['id']} {d['question']}" for d in handoff.plan.units[uid].decisions
              if d["blocking"] and not d.get("answer") and f"{uid}/{d['id']}" not in answered]
  frozen = core.run_mode(handoff.store)  # a decision without a stored mode: the frozen mode, else config.mode (U43)
  for d in handoff.plan.units[uid].decisions:  # an escalated pair's decision in leavemealone-mode is the judges' (section 13.2)
    record = answered.get(f"{uid}/{d['id']}") or {}
    by = record.get("by")
    if (record.get("mode") or frozen) == "leavemealone" \
        and by and not by.startswith("judges:") and any(pair in d["question"] for pair in handoff.escalated):
        problems.append(f"decision-ruler: {uid}: {d['id']} answered by {by} in leavemealone-mode: decide --judges <panel>")
  return problems


# The code-aware body rules, one problem `<rule>: <unit>: <line or reason>` each;
# `body-size`, `banned-term`, `mention`, `merge-marker` and `dod-missing` are `scan_text`'s raw rules.
RULES = {"form": rule_form, "checkbox": rule_checkbox, "placeholder": rule_placeholder,
         "consumes-undefined": rule_consumes_undefined, "consumes-producer": rule_consumes_producer,
         "global-constraints": rule_global_constraints, "review-focus": rule_review_focus,
         "review-focus-test": rule_review_focus_test, "step-group": rule_step_group,
         "step-scope": rule_step_scope, "behaviour": rule_behaviour, "interface-cite": rule_interface_cite,
         "decision-blocking": rule_decision_blocking}
ONLY_1_3_0 = ("review-focus", "review-focus-test", "step-group", "step-scope")  # the rules of a 1.3.0 body (spec section 3.2)


def scan_body(uid: str, body: str, handoff: graph.Handoff) -> list:
  """The 1.3.0 rules run on a 1.3.0 body of a 1.3.0 unit; a unit or a body of the other form gets the `form` and
  `behaviour` rules' word, not a 1.3.0 rule's complaint of a section it must not have."""
  only_1_3_0 = core.body.form(body) == "1.3.0" and handoff.plan.units[uid].form == "1.3.0"
  return [problem for name, rule in RULES.items() if only_1_3_0 or name not in ONLY_1_3_0 for problem in rule(uid, body, handoff)]


def step_count(body: str) -> tuple:
  """`(count, noun)`: the `B<n>` lines of a 1.3.1 body, else the Steps of a 1.3.0 body (spec section 3.2)."""
  if core.body.form(body) == "1.3.1":
    return len(core.body.behaviours(body)), "behaviours"
  return len(core.body.step_paths(body)), "Steps"


def numbers(uid: str, body: str, handoff: graph.Handoff) -> dict:
  """The proportion reviewer's evidence: bytes, the share inside fences (fence
  lines included), Steps, the Design range's bytes in the spec, and the ratio."""
  size, fenced, inside = len(body.encode("utf-8")), 0, False
  for line in body.splitlines(keepends=True):
    fence = bool(FENCE_LINE.match(line))
    inside = inside != fence
    fenced += len(line.encode("utf-8")) if inside or fence else 0
  _, start, end, _ = handoff.plan.units[uid].design_range
  if handoff.filed(uid) is None:  # U90: the range the body cites, carried through each later approval's line map
    start, end = handoff.design_span(uid)
  spec_lines = core.read_text(handoff.design_path).splitlines(keepends=True)
  spec_bytes = len("".join(spec_lines[start - 1:end]).encode("utf-8"))
  found = {"bytes": size, "fenced_share": round(fenced / size, 2) if size else 0.0,
           "steps": step_count(body)[0], "spec_range_bytes": spec_bytes,
           "ratio": round(size / spec_bytes, 2) if spec_bytes else 0.0}
  found["warnings"] = [f"{key} {found[key]:,} > {text}" for key, (limit, text) in WARN.items() if found[key] > limit]
  scope = [p for p, _ in handoff.plan.units[uid].scope]
  cites = sum(1 for p in CITE_RE.findall(body) if any(p == s or p.startswith(s.rstrip("/") + "/") or s.endswith("/" + p) for s in scope))
  if cites > SCOPE_CITES:
    found["warnings"].append(f"scope_cites {cites} > {SCOPE_CITES}")
  return found


def units_limits_problems(config: dict) -> list:
  """One `units.<key>` problem line per `units` limit that is not an integer within its range (spec section 6)."""
  units = config.get("units")
  if not isinstance(units, dict):
    return ["units: `units` must be an object"]
  problems = []
  for key, (low, high) in UNIT_LIMIT_RANGE.items():
    value = units.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < low or (high is not None and value > high):
      bound = f"at most {high}" if high is not None else f"at least {low}"
      problems.append(f"units: units.{key}: must be a positive integer, {bound} (got {value!r})")
  return problems


def unit_over_limits(uid: str, body: str, handoff: graph.Handoff) -> list:
  """One `units-limit` problem line per `units` limit the unfiled unit's body, Scope paths or Steps exceed (spec section 6)."""
  limits, problems = handoff.config["units"], []
  size = len(body.encode("utf-8"))
  if size > limits["max_body_kb"] * 1024:
    problems.append(f"units-limit: {uid}: units.max_body_kb {limits['max_body_kb']} ({limits['max_body_kb'] * 1024:,} bytes) "
                    f"is exceeded: the body is {size:,} bytes")
  files = len(handoff.plan.units[uid].scope)
  if files > limits["max_files"]:
    problems.append(f"units-limit: {uid}: units.max_files {limits['max_files']} is exceeded: {files} Scope paths")
  steps, noun = step_count(body)
  if steps > limits["max_steps"]:
    problems.append(f"units-limit: {uid}: units.max_steps {limits['max_steps']} is exceeded: {steps} {noun}")
  return problems


def scan_handoff(handoff: graph.Handoff) -> list:
  problems = units_limits_problems(handoff.config)
  valid = not problems
  for item in handoff.writes():
    if item[0] == "issue":
      dod = handoff.plan.units[item[1]].dod if item[1] != "tracking" else []
      problems += scan_text(item[4], handoff.config, "body", dod, label=item[1])
      problems += scan_text(item[2], handoff.config, "body", label=f"{item[1]} title")
      if item[1] != "tracking":
        problems += scan_body(item[1], item[4], handoff)
        if valid and handoff.filed(item[1]) is None:
          problems += unit_over_limits(item[1], item[4], handoff)
  return problems


def run(args):
  handoff = graph.load(core.store(core.git_toplevel(Path.cwd())), args.plan)
  if args.comment:
    path = Path(args.comment).expanduser().resolve()
    problems = scan_text(core.read_text(path), handoff.config, "comment", label=path.name)
  else:
    rows = []
    for uid in handoff.graph.order:
      found = numbers(uid, handoff.render_unit(uid), handoff)
      core.atomic_write(handoff.unit_file(uid).parent / "plan" / "scan" / f"{uid}.json", found)
      rows.append([uid] + [f"{found[k]:,}" for k in ("bytes", "fenced_share", "steps", "spec_range_bytes", "ratio")]
                  + ["; ".join(found["warnings"])])
    widths = [max(len(r[i]) for r in [["unit", "bytes", "fenced_share", "steps", "spec_range_bytes", "ratio", "warnings"]] + rows)
              for i in range(7)]
    for row in [["unit", "bytes", "fenced_share", "steps", "spec_range_bytes", "ratio", "warnings"]] + rows:
      print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())
    problems = scan_handoff(handoff)
  for problem in problems:
    print(problem)
  print("scan: clean" if not problems else f"scan: {len(problems)} problem(s)")
  return 1 if problems else 0
