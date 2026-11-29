# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U116's `sweep candidates` and `sweep record` and the store-level `sweep` kind (1.3 design sections 5.1, 5.3 and 6).

"""superegm sweep candidates|record: the sweep's helper calls (spec section 5.1), run under a `sweep` card on the artifact
`store`. Its files are the store-level `sweep/<sweep id>.json` and the report `sweep/<sweep id>.md`."""

WRITES = frozenset({"sweep"})  # the store kinds this subcommand writes: `sweep/<sweep id>.json` and `.md`
