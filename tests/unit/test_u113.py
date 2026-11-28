# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U113's tests (1.3 design sections 4.1 and 4.3, owned tracks and `superegm track`).

"""U113 (spec section 4.1, What a track is; section 4.3, The track subcommand): owned tracks `T<n>` in the store-level
`tracks/tracks.json`, and `superegm track` that adds, sets, links, re-origins, shows, lists and finds them."""

import argparse
import json

import pytest

import superegm
from superegm import track


@pytest.mark.parametrize("held", [None, "{", "[]", '{"origins": {}}'])
def test_tracks_store_kind_and_load(world, held):
  artifacts = world.artifacts
  store = superegm.Store(artifacts)
  if held is not None:
    (artifacts / "tracks").mkdir(parents=True)
    (artifacts / "tracks/tracks.json").write_text(held, encoding="utf-8")
  sweep_card, wave_card = world.open_card("sweep", "store"), world.open_card("wave", "store")
  assert "tracks" in superegm.Store.LEVEL and store.path("tracks", "tracks") == artifacts / "tracks/tracks.json"
  assert store.kind_of(artifacts / "tracks/tracks.json") == "tracks" and track.WRITES == frozenset({"tracks", "runcards"})
  if held is None:
    assert track.load(store) == {"tracks": [], "origins": {}}
  else:
    with pytest.raises(superegm.HandoffError):
      track.load(store)
  assert superegm.require_runcard(argparse.Namespace(runcard=sweep_card), {"sweep"})["artifact"] == "store"
  with pytest.raises(superegm.HandoffError, match="^runcard: "):
    superegm.require_runcard(argparse.Namespace(runcard=wave_card), {"wave"})
