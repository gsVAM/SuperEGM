# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U34's tests: the team brainstorm (the brainstorm.team key, the cartographer, the teammates' briefs, the skill's team mode and the platform's agent-teams facts).
# Modified by SuperEGM (gsVAM), 2026: U130's tests: zoom-out applies The Algorithm (1.3.1 design section 8): the standard, the persona's two modes and the Skeptic's lenses.

"""U34: the team brainstorm."""

import json, re
import pytest
from conftest import ROOT, REPO, set_config
from test_skeleton import frontmatter, FINDINGS_LINE, IDS
import superegm


@pytest.mark.parametrize("brainstorm, team, message", [
  ({"team": True}, True, None), ({}, False, None),
  ({"team": "yes"}, None, "brainstorm.team must be true or false"), ("on", None, "brainstorm must be an object")])
def test_brainstorm_team_key(world, brainstorm, team, message):
  assert superegm.DEFAULT_CONFIG["brainstorm"] == {"team": False}
  set_config(world, repo=REPO, brainstorm=brainstorm)
  if message:
    with pytest.raises(superegm.HandoffError, match=re.escape(message)):
      superegm.load_config(world.repo)
    return
  assert superegm.load_config(world.repo)["brainstorm"] == {"team": team}


def test_cartographer_adapter_and_persona():
  adapter, persona = ROOT / ".claude-plugin/agents/cartographer.md", ROOT / "agents/cartographer.md"
  meta = frontmatter(adapter)
  assert (meta["name"], meta["tools"], meta["model"], meta["omitClaudeMd"]) == ("cartographer", ["Read", "Grep", "Glob"], "inherit", True)
  assert "memory" not in meta
  text = adapter.read_text(encoding="utf-8")
  assert "${CLAUDE_PLUGIN_ROOT}/agents/cartographer.md" in text and "Added by SuperEGM (gsVAM), 2026:" in text and "no isolation" in text
  canonical = frontmatter(persona)
  assert canonical["name"] == "cartographer" and canonical["license"] == "Apache-2.0" and not {"tools", "omitClaudeMd"} & set(canonical)
  body = persona.read_text(encoding="utf-8")
  for needle in ("Added by SuperEGM (gsVAM), 2026:", "`orient/map.md`", "`superegm orient`", "where the topic's concerns live", "what calls what",
                 "what tests pin", "what the repository's own docs say", "surprise a newcomer", "by message", "no file"):
    assert needle in body, needle
  assert FINDINGS_LINE not in body and "regression:" not in body
  manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
  assert "./.claude-plugin/agents/cartographer.md" in manifest["agents"] and IDS[10] == "cartographer"


TEAMMATES = ROOT / "skills/brainstorming/references/teammates.md"
BRIEFS = [("The dispatch", n) for n in ("the topic", "the owner's words so far", "`Mode: BRAINSTORM`", "`superegm:cartographer`", "`superegm:design`",
                                        "`superegm:zoom-out`", "`superegm:comprehension`", "no target file to read", "no incomplete review to report",
                                        "not the findings line", "writes no file", "the cartographer's notes")] + [
         ("The message form", n) for n in ("approach:", "costs:", "questions:", "saw:", "notes:", "ask cartographer:", "its return")] + [
         ("Cartographer", n) for n in ("`orient/map.md`", "no `orient` call", "who calls X", "what covers Y", "the three things that would surprise a newcomer")] + [
         ("Architect", "designs against the notes"), ("Skeptic", "failure modes"), ("Skeptic", "what the owner will regret"),
         ("Skeptic", "the cheapest alternative"), ("Advocate", "what they see, type, wait for"), ("Advocate", "the operator's day")]


def test_teammates_reference_briefs():
  text = TEAMMATES.read_text(encoding="utf-8")
  assert text.startswith("<!-- Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0.") and "Added by SuperEGM (gsVAM), 2026:" in text
  sections = dict(zip(re.findall(r"^## (.+)$", text, re.M), re.split(r"^## .+$", text, flags=re.M)[1:]))
  assert list(sections) == ["The dispatch", "The message form", "Cartographer", "Architect", "Skeptic", "Advocate"]
  for section, needle in BRIEFS:
    assert needle in sections[section], (section, needle)
  assert not re.search(r"Blocker|Major|Nit", text)


SKILL = ("`/superegm:brainstorming --team`", "`brainstorm.team`", "`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`", "never in `settings.json`",
         "`references/teammates.md`", "`superegm:cartographer`", "`name: cartographer`", "within ten minutes", "shutdown request", "`Mode: BRAINSTORM`",
         "`superegm:design`", "`superegm:zoom-out`", "`superegm:comprehension`", "one approach", "`## Alternatives Considered`", "`team: on`",
         "`team: off (subagents)`", "`saw:`", "one at a time", "no mailbox", "without `name`", "under `-p`", "returns in the same turn", "split-pane", "not asked for",
         "the cartographer's notes", "`name: architect`", "`name: skeptic`", "`name: advocate`", "one Bash `date`", "at its next turn",
         "the cartographer's `saw:` line answers the probe", "`not reported`")


@pytest.mark.parametrize("needle", SKILL)
def test_brainstorming_team_mode_prose(needle):
  text = (ROOT / "skills/brainstorming/SKILL.md").read_text(encoding="utf-8")
  assert needle in text, needle
  assert text.index("## Think Wide With a Team") < text.index("## Play It Back")
  assert len(text.split("---", 2)[2].strip().encode("utf-8")) <= 24_000


FACTS = ("`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`", "in-process teammate mode", "`SendMessage`", "every named call launches a teammate", "split-pane",
         "`-p` spawns none", "may reject a shutdown", "a resumed lead has none", "`omitClaudeMd` is not applied", "assumed yes",
         "never in `settings.json`", "SessionStart hooks run for sessions, not for Agent-tool subagents", "the cartographer's `saw:` line")


@pytest.mark.parametrize("needle", FACTS)
def test_platform_reference_carries_the_agent_teams_facts(needle):
  assert needle in (ROOT / "skills/using-superegm/references/claude-code-tools.md").read_text(encoding="utf-8"), needle


def test_brainstorm_refuses_an_unknown_subkey(world):
  set_config(world, repo=REPO, brainstorm={"teams": True})
  with pytest.raises(superegm.HandoffError, match=re.escape("unknown brainstorm keys ['teams']")):
    superegm.load_config(world.repo)


ROUND_1 = [("skills/brainstorming/SKILL.md", n) for n in (
             "a missing key reads false", "tell the owner you are waiting on the cartographer", "a second Bash `date`",
             "a report in your inbox at that turn is merged", "once you take the fallback, a teammate's later message is not merged",
             "a report found after an approach is written `not reported` replaces that line", "when the team or its fallback ran")] + [
           ("skills/brainstorming/references/teammates.md", n) for n in (
             "its prompt carries the four things above", "the instructions it overrides", "a report not in the message form")] + [
           ("agents/cartographer.md", n) for n in ("a null `opened_at`", "the newest handoff whose directory holds a map", "every map is a lead")] + [
           (".claude-plugin/agents/cartographer.md", "the message form and your brief")] + [
           ("skills/using-superegm/references/claude-code-tools.md", n) for n in (
             "a named one runs as an ordinary subagent", "while agent teams are off")]


@pytest.mark.parametrize("path, needle", ROUND_1)
def test_round_1_review_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), needle


ROUND_2 = [("skills/brainstorming/SKILL.md", n) for n in (
             "a value neither `true` nor `false`", "`false` or a missing key is no ask, and you say nothing", "tell the owner you are waiting on the three",
             "there is no fallback once the three run", "`fallback` typed while waiting on the cartographer takes the fallback at once",
             "a next turn less than ten minutes after the `date` with nothing in the inbox", "`fallback` typed while waiting on the three")] + [
           ("skills/brainstorming/references/teammates.md", n) for n in (
             "the lead pastes the override block below", "## The dispatch` is the lead's own and is not pasted",
             "Set aside the adapter's \"Before returning findings, read the target and every supplied standard\"",
             "the zoom-out persona's \"Perform codebase searches\"")] + [
           ("skills/using-superegm/references/claude-code-tools.md", "under `-p` a named call is a subagent, to which it is applied")]


@pytest.mark.parametrize("path, needle", ROUND_2)
def test_round_2_review_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), needle


def test_teammates_override_is_one_fenced_block_quoting_what_it_overrides():
  text = TEAMMATES.read_text(encoding="utf-8")
  dispatch = text.split("## The dispatch", 1)[1].split("## The message form", 1)[0]
  blocks = re.findall(r"^```\n(.*?)^```$", dispatch, re.M | re.S)
  assert len(blocks) == 1, blocks
  for needle in ("no target file to read", "no incomplete review to report", "not the findings line",
                 "Before returning findings, read the target and every supplied standard",
                 "report an incomplete review instead of a verdict", "Perform codebase searches", "ask the cartographer"):
    assert needle in blocks[0], needle


ROUND_3 = [("skills/brainstorming/SKILL.md", n) for n in (
             "after the asking message, tell the owner again", "with some of the three's reports in",
             "a cartographer message that is not its notes", "ten minutes or more after the `date` with the cartographer's notes not in",
             "notes already in your inbox win over `fallback`", "the owner's answers to the ranked questions",
             "- the owner's answers to the team's questions")]


@pytest.mark.parametrize("path, needle", ROUND_3)
def test_round_3_review_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), needle


ROUND_4 = [("skills/brainstorming/SKILL.md", n) for n in (
             "if it has sent you nothing at all", "with no message of any kind from the cartographer",
             "the mailbox works, so ask it once for its notes and keep waiting", "ten minutes counts per teammate",
             "rank no question and ask the owner nothing until all three are in or written `not reported`")]


@pytest.mark.parametrize("path, needle", ROUND_4)
def test_round_4_review_prose(path, needle):
  assert needle in (ROOT / path).read_text(encoding="utf-8"), needle


NAMES = ("Question every requirement", "Delete", "Simplify", "Accelerate", "Automate last")  # The Algorithm, in order (spec §8)
STANDARD = ROOT / "resources/document_standards/zoom-out-standard.md"
PERSONA = ROOT / "agents/zoom-out.md"


@pytest.mark.parametrize("step, needles", [
    ("Question every requirement", ("the owner's words", "an earlier version had it", "Project Alignment", "Symptom vs. Root Cause")),
    ("Delete", ("Codebase Reuse", "this already exists, so delete the new one")),
    ("Simplify", ("YAGNI", "Premature Optimization", "Minimalist Data Flow", "Architectural Dead-Ends", "Workarounds vs. Structural Fixes",
                  "Right Placement", "Pattern Consistency", "Platform Standards", "Anti-Patterns")),
    ("Accelerate", ("waits, round trips and serial gates",)),
    ("Automate last", ("steps 1 to 4",)),
])
def test_the_standard_applies_the_five_steps_in_order(step, needles):
  # step 0 (the context check) and the altitude ground rule come first, then the five steps in order; a step's part runs from its name to the next step's name, the last to the end of the file
  text = STANDARD.read_text(encoding="utf-8")
  starts = [text.index(n) for n in NAMES]
  assert starts == sorted(starts)
  assert text.index("## 0. Context Sufficiency") < starts[0] and text.index("Premature Detail") < starts[0]
  assert "A later step's finding about something an earlier step would delete is not reported" in text
  i = NAMES.index(step)
  part = text[starts[i]:(starts + [len(text)])[i + 1]]
  assert all(n in part for n in needles), [n for n in needles if n not in part]


@pytest.mark.parametrize("step, needles", [
    ("Question every requirement", ("Confirm Root Problem Focus",)),
    ("Delete", ("Verify Reuse with Code Search",)),
    ("Simplify", ("YAGNI",)),
    ("Accelerate", ("round trips",)),
    ("Automate last", ("steps 1 to 4",)),
])
def test_the_persona_review_mode_applies_the_five_steps_in_order(step, needles):
  # review: from `### IF Mode: REVIEW` to `# Output Format`; it points at the standard, opens with the context check and the altitude ground rule, then runs the five steps in order
  persona = PERSONA.read_text(encoding="utf-8")
  review = persona.split("### IF Mode: REVIEW", 1)[1].split("# Output Format", 1)[0]
  starts = [review.index(n) for n in NAMES]
  assert starts == sorted(starts)
  assert review.index("Context Sufficiency") < starts[0] and review.index("Premature Detail") < starts[0]
  assert "`resources/document_standards/zoom-out-standard.md`" in review
  assert "A later step's finding about something an earlier step would delete is not reported" in review
  i = NAMES.index(step)
  part = review[starts[i]:(starts + [len(review)])[i + 1]]
  assert all(n in part for n in needles), [n for n in needles if n not in part]


def test_the_persona_brainstorm_mode_keeps_its_steps_and_weighs_by_the_five():
  # brainstorm: from `### IF Mode: BRAINSTORM` to `### IF Mode: REVIEW`; persona: the whole file. Its three steps stand word for word (teammates.md quotes step 2), one line weighs the concept by the five steps, and the line naming the `proportion` seat says they do not apply there
  persona = PERSONA.read_text(encoding="utf-8")
  brainstorm = persona.split("### IF Mode: BRAINSTORM", 1)[1].split("### IF Mode: REVIEW", 1)[0]
  for line in ("1. **YAGNI Assessment**: Does this feature actually need to exist right now?",
               "2. **Codebase Reuse**: Perform codebase searches to identify existing components that could fulfill the feature's intent.",
               "3. Report complexity risks and reuse opportunities back to the orchestrator."):
    assert line in brainstorm, line
  assert "the five steps" in brainstorm
  assert any("`proportion`" in line and "do not apply" in line for line in persona.splitlines())


def test_the_skeptic_takes_the_five_steps_as_its_lenses():
  # skeptic: teammates.md's `## Skeptic` section, lower-cased; the five steps are its lenses, in order, beside its pinned phrases
  skeptic = TEAMMATES.read_text(encoding="utf-8").split("## Skeptic", 1)[1].split("## Advocate", 1)[0].lower()
  starts = [skeptic.index(n.lower()) for n in NAMES]
  assert starts == sorted(starts)
  assert all(p in skeptic for p in ("failure modes", "what the owner will regret", "the cheapest alternative"))

