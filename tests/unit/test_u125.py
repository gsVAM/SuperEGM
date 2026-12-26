# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U125 (1.3.1 design section 6.1)

"""U125 (1.3.1 design section 6.1): `superegm messages post|read`, the handoff's message board. Fixtures: conftest's
`world`, whose plan is replaced by one of units U07 to U09 (the 1.3.0 unit form) and graphed."""

import json
import re
from pathlib import Path

import pytest

from conftest import UNITS, make_plan, state_of

UNITS_07 = UNITS.replace("U03", "U09").replace("U02", "U08").replace("U01", "U07")


@pytest.fixture
def board(world, tmp_path):
  """The world graphed over units U07 to U09: `(store, handoff id, the handoff's directory)`."""
  import superegm
  plan = make_plan(tmp_path / "plans07", world.repo, UNITS_07)
  code, out = world.run("graph", "--plan", plan)
  assert code == 0, out
  hid = state_of(world)["handoff_id"]
  store = superegm.Store(world.artifacts, handoff_id=hid)
  return store, hid, world.artifacts / hid


def test_board_store_kinds(board):
  store, _, base = board
  assert store.path("messages") == base / "messages.jsonl" and store.kind_of(base / "messages.jsonl") == "messages"
  assert store.path("messages_archive") == base / "messages-archive.json"
  assert store.kind_of(base / "messages-archive.json") == "messages_archive"
  assert store.path("launches", "U07_r2_messages.json") == base / "launches/U07_r2_messages.json"
  assert store.kind_of(base / "launches/U07_r2_messages.json") == "launches"
  assert store.kind_of(base / "state.json") == "state" and store.kind_of(base / "notes.json") == "file"
  from superegm import messages
  assert messages.WRITES == frozenset({"messages", "launches"})
