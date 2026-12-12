# Copyright 2026 Google LLC.
# SPDX-License-Identifier: Apache-2.0
# Modified by SuperEGM (gsVAM), 2026: one host, the allow-list of section 15 and the three-file hook rule;
# three-file hook rule, hook hash, effects checks; the inbox skill (U23); the driver skill (U24); the inbox typed (U72); the brainstorming companion scripts packed (U83); the retro skill (U87); the sweep skill (U117, 1.3 design section 5.1); the docs pages the README's sections moved to.

"""Build the runtime folder and a reproducible ZIP without development files."""

# Modified by the elephant-goldfish-model Astra fork (gsVAM), 2026: ships the
# handoff and wave skills, the shared handoff helper, the change-review
# persona and the handoff standard.

import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile

SHARED = (
    "plugin.json", "LICENSE", "LICENSE-MIT", "README.md",
    "skills/*/SKILL.md", "skills/*/*.md", "skills/*/examples/*.md",
    "skills/*/*.sh", "skills/*/*.ts", "skills/*/*.js", "skills/*/*.dot",
    "skills/*/assets/*.svg", "skills/*/assets/*.png", "skills/*/references/*.md",
    "skills/*/scripts/*.py", "skills/*/scripts/superegm/*.py", "skills/brainstorming/scripts/*",
    "skills/*/references/*.json", "agents/*.md", "resources/*.md",
    "resources/document_standards/*.md", "docs/index.md", "docs/getting_started.md",
    "docs/claude.md", "docs/faq.md", "docs/privacy.md", "docs/releases.md",
    "docs/why.md", "docs/memory-and-context.md", "docs/tour.md", "docs/workflow.md", "docs/practices.md",
    "docs/identity.md", "docs/tracks-and-sweep.md", "docs/leaders.md", "docs/setup.md",
    "docs/configuration.md", "docs/skills.md", "docs/credits.md",
    "docs/assets/*.svg", "docs/assets/*.png",
    "hooks/hooks.json", "hooks/run-hook.cmd", "hooks/session-start",
    ".claude-plugin/plugin.json", ".claude-plugin/icon.png",
    ".claude-plugin/agents/*.md",
)
HOOK_FILES = {"hooks/hooks.json", "hooks/run-hook.cmd", "hooks/session-start"}
MANIFEST = ".claude-plugin/plugin.json"
SKILLS = (
    "brainstorming", "draft", "review-spec", "plan", "review-plan", "file", "wave",
    "interrupt", "clean", "finishing-a-development-branch", "integrate", "judges",
    "test-driven-development", "systematic-debugging", "verification-before-completion",
    "writing-skills", "using-superegm", "drift-report", "orient", "inbox", "driver", "retro", "sweep",
)
IDS = (
    "design", "zoom-out", "comprehension", "codebase-details", "readiness",
    "structural", "style", "change-review", "judge", "foreman",
)
REQUIRED_SHARED = (
    "plugin.json", "LICENSE", "LICENSE-MIT", "README.md", MANIFEST,
    "hooks/hooks.json", "hooks/run-hook.cmd", "hooks/session-start",
    "docs/index.md", "docs/getting_started.md", "docs/claude.md", "docs/faq.md",
    "docs/privacy.md", "docs/releases.md",
    "docs/why.md", "docs/memory-and-context.md", "docs/tour.md", "docs/workflow.md", "docs/practices.md",
    "docs/identity.md", "docs/tracks-and-sweep.md", "docs/leaders.md", "docs/setup.md",
    "docs/configuration.md", "docs/skills.md", "docs/credits.md",
    "resources/README.md", "resources/execution_instructions.md",
    "skills/draft/references/design_doc.md",
    "skills/plan/scripts/superegm.py",
    "skills/plan/references/handoff_plan.md",
    "skills/plan/references/issue_template.md",
    "skills/plan/references/handoff_config.md",
    "skills/wave/references/foreman_brief.md",
    "skills/wave/references/builder_orders.md",
    "skills/review-spec/references/review_loop.md",
    "skills/review-spec/references/resolve.md",
) + tuple(
    f"skills/{skill}/{name}"
    for skill in SKILLS
    for name in ("SKILL.md", "assets/icon.svg")
) + tuple(
    f"{folder}/{name}.md"
    for folder in ("agents", ".claude-plugin/agents")
    for name in IDS
) + tuple(
    f"resources/document_standards/{name}-standard.md" for name in (
        "feature-spec", "heilmeier", "implementation-readiness",
        "re-implementation", "zoom-out", "handoff",
    )
)


FRONTMATTER_KEY = re.compile(r"^([A-Za-z_-]+):\s?(.*)$")
EFFECT_KINDS = ("github-write", "remote-branch", "start-session", "state-store", "destructive-local")
TYPED_SKILLS = frozenset((  # section 14: every external skill, the two gates, draft, drift-report
    "review-spec", "plan", "review-plan", "file", "wave", "interrupt", "clean",
    "finishing-a-development-branch", "integrate", "judges", "draft", "drift-report", "orient", "driver",
    "inbox", "retro", "sweep",
))


def read_frontmatter(path: Path) -> dict[str, str]:
  """Return the top-level frontmatter keys of a SKILL.md in file order."""
  text = path.read_text(encoding="utf-8")
  if not text.startswith("---\n"):
    raise ValueError(f"Frontmatter must open {path}")
  fields: dict[str, str] = {}
  key = None
  for line in text.split("\n")[1:]:
    if line == "---":
      break
    match = FRONTMATTER_KEY.match(line)
    if match:
      key, fields[key] = match.group(1), match.group(2)
    elif key and line.startswith(" "):
      fields[key] = f"{fields[key]} {line.strip()}".strip()
  return fields


def check_effects(root: Path) -> None:
  """Refuse a SKILL.md whose effects frontmatter breaks section 6."""
  for path in sorted(root.glob("skills/*/SKILL.md")):
    name, fm = path.parent.name, read_frontmatter(path)
    effects = fm.get("effects")
    kinds = fm.get("effect_kinds", "").strip("[]").replace(",", " ").split()
    unknown = [kind for kind in kinds if kind not in EFFECT_KINDS]
    typed = fm.get("disable-model-invocation") == "true"
    if effects is None:
      reason = "effects missing"
    elif effects not in ("none", "working-tree", "external"):
      reason = f"unknown effects {effects}"
    elif effects == "external" and not kinds:
      reason = "effect_kinds missing"
    elif unknown:
      reason = f"unknown effect kind {unknown[0]}"
    elif effects == "external" and not typed:
      reason = "external but not disable-model-invocation: true"
    elif name in TYPED_SKILLS and not typed:
      reason = "typed but not disable-model-invocation: true"
    else:
      continue
    raise ValueError(f"Effects: {name}: {reason}")


def check_hooks(root: Path, manifest: dict) -> None:
  """Refuse a fourth hook file, a stale or missing hash, or a second hook entry."""
  for path in sorted(root.glob("hooks/**/*")):
    relative = path.relative_to(root).as_posix()
    if path.is_file() and relative not in HOOK_FILES:
      raise ValueError(f"Hooks: {relative} is not one of the three hook files")
  if "hook_sha256" not in manifest.get("superegm", {}):
    raise ValueError(f"Hooks: hook_sha256 missing from {MANIFEST}")
  digest = hashlib.sha256((root / "hooks/session-start").read_bytes()).hexdigest()
  if manifest["superegm"]["hook_sha256"] != digest:
    raise ValueError("Hooks: hook_sha256 does not match hooks/session-start")
  hooks = json.loads((root / "hooks/hooks.json").read_text(encoding="utf-8")).get("hooks", {})
  entries = hooks.get("SessionStart") or [{}]
  commands = entries[0].get("hooks") or [{}]
  if (list(hooks), len(entries), len(commands), commands[0].get("type")) != (
      ["SessionStart"], 1, 1, "command"):
    raise ValueError("Hooks: hooks.json must declare one SessionStart command hook")


def build(root: Path, output: Path) -> tuple[Path, Path]:
  """Write a new runtime folder and ZIP; refuse unsafe inputs or overwrites."""
  root = root.resolve()
  folder = output.resolve() / "superegm"
  archive = folder.with_suffix(".zip")
  if any(path.exists() or path.is_symlink() for path in (folder, archive)):
    raise ValueError("Output folder or ZIP already exists")
  if folder == root or root.is_relative_to(folder):
    raise ValueError("Output must not contain the source tree")
  files = set()
  for pattern in SHARED:
    for path in root.glob(pattern):
      relative = path.relative_to(root)
      if any((root / Path(*relative.parts[:i])).is_symlink()
             for i in range(1, len(relative.parts) + 1)):
        raise ValueError(f"Symlink in runtime path: {relative}")
      if not path.resolve().is_relative_to(root):
        raise ValueError(f"Path outside source: {relative}")
      if path.is_file():
        files.add(relative)
  for name in REQUIRED_SHARED:
    if Path(name) not in files:
      raise ValueError(f"Missing required file: {name}")
  check_effects(root)
  manifest = json.loads((root / MANIFEST).read_text())
  check_hooks(root, manifest)
  portable = json.loads((root / "plugin.json").read_text())
  if manifest.get("hooks") or portable.get("hooks"):
    raise ValueError("Directory packages cannot contain hooks")
  for metadata in (manifest, portable):
    if any(metadata.get(key) for key in ("mcpServers", "mcp", "apps")):
      raise ValueError("This runtime builder does not package MCP or app dependencies")
  agents = manifest.get("agents", [])
  if not isinstance(agents, (str, list)):
    raise ValueError(f"Invalid manifest agents: {agents!r}")
  references = [agents] if isinstance(agents, str) else list(agents)
  references.append(manifest.get("icon", "./.claude-plugin/icon.png"))
  for reference in references:
    path = Path(reference)
    if path.is_absolute() or ".." in path.parts or path not in files:
      raise ValueError(f"Unbundled manifest reference: {reference}")
  output.mkdir(parents=True, exist_ok=True)
  folder.mkdir()
  with tempfile.TemporaryDirectory(prefix=".superegm-", dir=output) as temporary:
    staged = Path(temporary) / archive.name
    with zipfile.ZipFile(staged, "x", zipfile.ZIP_DEFLATED) as bundle:
      for relative in sorted(files):
        data = (root / relative).read_bytes()
        destination = folder / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        destination.chmod(0o644)
        info = zipfile.ZipInfo(relative.as_posix(), (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        bundle.writestr(info, data)
    # Windows exclusive file creation can follow a dangling symlink. Linking
    # the completed ZIP claims the final directory entry without following it.
    archive.hardlink_to(staged)
  return folder, archive


if __name__ == "__main__":
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--output", required=True, type=Path)
  args = parser.parse_args()
  runtime, bundle = build(Path(__file__).resolve().parents[1], args.output)
  print(f"Runtime: {runtime}\nZIP: {bundle}")
