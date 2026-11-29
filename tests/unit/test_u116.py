# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U116's tests (1.3 design sections 5.1, 5.3 and 6, `superegm sweep candidates` and `sweep record`).

"""U116 (spec section 5.1, What it looks for; section 5.3, What the owner gets): the store-level `sweep` kind,
`superegm sweep candidates` writing `sweep/<sweep id>.json` from the TODO, spec and rules-file sources read at `HEAD`, and
`superegm sweep record` storing one batch's checked answers and rewriting `sweep/<sweep id>.md`."""

import pytest

import superegm
from superegm import sweep


def test_sweep_store_kind(world):
  # sweep is a store-level kind whose .json and .md files Store.path and Store.kind_of agree on
  artifacts = world.artifacts
  store = superegm.Store(artifacts)
  assert "sweep" in superegm.Store.LEVEL and sweep.WRITES == frozenset({"sweep"})
  assert store.path("sweep", "20261125-1") == artifacts / "sweep/20261125-1.json"
  assert store.path("sweep", "20261125-1.md") == artifacts / "sweep/20261125-1.md"
  assert store.kind_of(artifacts / "sweep/20261125-1.md") == store.kind_of(artifacts / "sweep/20261125-1.json") == "sweep"
