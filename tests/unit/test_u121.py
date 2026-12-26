# Copyright 2026 gsVAM. SPDX-License-Identifier: Apache-2.0
# Added by SuperEGM (gsVAM), 2026: U121's pins of the 1.3.1 unit form (1.3.1 design sections 3.1 and 3.2).

"""U121: `graph` parses and renders a 1.3.1 unit (a `Behaviours` section), `body.behaviours` and `body.form` read a
rendered body, `scan` gains the `behaviour` rule and counts behaviours where it counted Steps, the post-mortem's planned
steps count behaviours and `tdd-order` skips a 1.3.1 body; a 1.3.0 plan is read as in 1.3, case beside case."""

import pytest
from superegm import body

HEAD = "<!-- superegm:handoff=h unit=U01 spec=abc -->\n# U01 — t\n\n"
STEPS = "## Steps\n1. Write the failing test `test_a` in `tests/test_a.py`:\n   Implement `a()` in `src/a.py`.\n"


@pytest.mark.parametrize("sections, behaviours, form", [
    ("## Behaviours\n- B1: an empty input — returns 0 (§3.2)\n- B2: a negative input — exits 1 (§3.2)\n",
     [("B1", "an empty input — returns 0 (§3.2)"), ("B2", "a negative input — exits 1 (§3.2)")], "1.3.1"),
    ("## Behaviours\n- none: a prose-only unit\n", [], "1.3.1"),
    ("## Review focus (this unit)\n- U01: x — y; pinned by `test_a`\n\n" + STEPS, [], "1.3.0"),
    ("## Behaviours\n\n" + STEPS, [], "1.3.0"),  # an empty heading a template left
    ("## Notes\n- B1: misplaced — not a behaviour (§3.2)\n\n" + STEPS, [], "1.3.0"),
])
def test_behaviours_and_form_read_a_body(sections, behaviours, form):
    # §3.2: a body is 1.3.1 when its `## Behaviours` section holds a `- B<n>:` or `- none:` line; every other body is 1.3.0
    text = HEAD + sections + "\n## Decide before build\n- none\n"
    assert body.behaviours(text) == behaviours
    assert body.form(text) == form
