#!/bin/bash
# Run every repository linter. Used locally and by .github/workflows/lint.yml.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

status=0

echo "==> shellcheck (config: .shellcheckrc)"
shellcheck scripts/*.sh || status=1

echo "==> fixed-format mainframe source (scripts/lint_fixed_format.py)"
python3 scripts/lint_fixed_format.py app || status=1

echo "==> linter self-tests"
python3 -m unittest discover -s scripts/tests -q || status=1

exit "$status"
