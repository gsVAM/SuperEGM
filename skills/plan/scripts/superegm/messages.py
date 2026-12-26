# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: the handoff's message board, `messages post|read` (U125, 1.3.1 design section 6.1).

"""superegm messages post|read: the handoff's append-only message board, `<store>/<handoff>/messages.jsonl`."""

WRITES = frozenset(["messages", "launches"])  # the store kinds this subcommand writes: the board, and a launch's read cursor
