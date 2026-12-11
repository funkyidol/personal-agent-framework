#!/usr/bin/env python3
"""Unit checks for the shared helpers."""

import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(
    0,
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "lib"
    ),
)

from paf_common import (  # noqa: E402
    PlanError,
    observed_cases,
    parse_yaml,
    redact_secrets,
    scope_ok,
)


def main():
    assert scope_ok("src/a/b", ["src/**"])
    assert not scope_ok("src/a/b", ["src/*"])
    assert scope_ok("src", ["src/**"])
    assert scope_ok("src/a.test.ts", ["**/*.test.*"])
    assert not scope_ok("src/a.ts", ["**/*.test.*"])
    assert scope_ok("./src/a", ["src/**"])

    assert observed_cases("--- PASS: TestA\n--- PASS: TestB\nok  pkg  0.1s") == 2
    assert observed_cases("3 tests completed") == 3
    assert observed_cases("Tests: 4 passed, 4 total") == 4

    try:
        parse_yaml("a: 1\na: 2\n")
    except PlanError as exc:
        assert "duplicate key" in str(exc), exc
    else:
        raise AssertionError("duplicate key was accepted")

    os.environ["PAF_TEST_SECRET"] = "supersecret-value"
    assert "supersecret-value" not in redact_secrets("token supersecret-value end")

    print("unit checks ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
