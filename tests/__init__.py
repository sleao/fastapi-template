"""The test suite.

Asserts in the step modules (``tests/steps.py``, ``tests/<module>/steps.py``)
report their values on failure only if pytest rewrites them, and on its own
pytest rewrites only test files and conftests: this asks it for every step
module, before any is imported.
"""

from pathlib import Path

import pytest

TESTS_ROOT = Path(__file__).parent

pytest.register_assert_rewrite(
    *(
        ".".join(("tests", *steps_path.relative_to(TESTS_ROOT).with_suffix("").parts))
        for steps_path in TESTS_ROOT.rglob("steps.py")
    )
)
