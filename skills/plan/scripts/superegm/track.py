# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U113's owned tracks and the `track` subcommand (1.3 design sections 4.1 and 4.3).

"""superegm track: the owned tracks `T<n>` of the store, kept in `<artifacts_dir>/tracks/tracks.json` (spec section 4.1)."""

import json

import superegm as core

WRITES = frozenset(["tracks", "runcards"])  # the store kinds this subcommand writes
CONFIG_DEFAULTS, INIT_STEP, DOCTOR_CHECKS = {}, "", None  # no config key, init line or doctor line of its own (U32)


def load(store: core.Store) -> dict:
  """`{"tracks": [<owned track>], "origins": {<derived track id>: <origin id>}}`; a missing file reads as no owned
  tracks, a file that is not a JSON object holding a `tracks` list is a `HandoffError`."""
  path = store.path("tracks", "tracks")
  if not path.is_file():
    return {"tracks": [], "origins": {}}
  try:
    data = json.loads(core.read_text(path))
  except ValueError as error:
    raise core.HandoffError(f"track: {path} is not JSON: {error}") from None
  if not isinstance(data, dict) or not isinstance(data.get("tracks"), list) or not isinstance(data.get("origins") or {}, dict):
    raise core.HandoffError(f"track: {path} is not a JSON object holding a `tracks` list")
  return {"tracks": data["tracks"], "origins": data.get("origins") or {}}
