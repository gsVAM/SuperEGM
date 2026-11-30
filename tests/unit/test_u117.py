# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U117's tests, 1.3 design section 5.1: the sweep skill.

"""U117: the `/superegm:sweep` skill: typed only, the helper calls it drives, and that it changes nothing."""

import re

import pytest
from conftest import ROOT


def text(path):
  return (ROOT / path).read_text(encoding="utf-8")


def test_sweep_is_typed_only():
  # using-superegm lists /superegm:sweep under "## Typed only", before "## May be auto-invoked"
  typed = text("skills/using-superegm/SKILL.md").split("## Typed only", 1)[1].split("## May be auto-invoked", 1)[0]
  assert "/superegm:sweep" in typed
