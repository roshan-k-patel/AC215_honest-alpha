#!/usr/bin/env sh
# Run from the repository root. TEST_DATABASE_URL enables real ledger integration.
set -eu
mkdir -p test-results
node --check src/api/api/static/workspace.js
node --check src/api/api/static/results.js
uvx --from ruff==0.14.6 ruff check --select E9,F63,F7,F82 src/api/api src/test_interface/test_interface src/harness/harness src/scorer/scorer src/generator/generator
for service in api test_interface harness scorer generator; do
  (cd "src/$service" && uv run --frozen --with pytest-cov==7.0.0 pytest -q --cov="$service" --cov-fail-under=50 --cov-report=term --cov-report="xml:../../test-results/$service-coverage.xml" --junitxml="../../test-results/$service-tests.xml")
done
