#!/usr/bin/env bash
# test.sh [fast|all] — run the test suites (MYLA-58).
#
#   fast  the burn tests that take less than about 4 seconds each
#   all   the whole burn suite (the default)
#
# Uses only the standard library's unittest (pytest works too: uv run pytest).
# The compiler (bootstrapped from bootstrap/seed.s) and the tools the tests
# need are built once and cached in build/test-tools/.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

mode="${1:-all}"
py="${PYTHON:-python3}"

case "$mode" in
    all)
        $py -m unittest discover -s tests/burn -t .
        ;;
    fast)
        # the suites that take less than 10 s on CI's machine of this kind
        # (tests/burn/_weights.py, MYLA-2060), side by side; `all` has every one
        $py scripts/test-target.py host --shorter 10 --slowest 0
        ;;
    *)
        echo "usage: $0 [fast|all]" >&2
        exit 2
        ;;
esac
