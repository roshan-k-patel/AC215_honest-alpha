#!/bin/sh
# Checks the append-only grants from inside the running postgres container, as the application
# role. Exits 1 if the role can update or delete a log row, or cannot insert. Run: make db-check
# Lives outside db/ on purpose: everything in db/ is executed by the postgres init.
set -eu
: "${APP_DB_USER:=app}"
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD must be set}"
export PGPASSWORD="$APP_DB_PASSWORD"
run() { psql -X -q -v ON_ERROR_STOP=1 -h localhost -U "$APP_DB_USER" -d "${POSTGRES_DB:-honest_alpha}" -c "$1" >/dev/null 2>&1; }
fail=0
expect_ok()   { if run "$1"; then echo "ok      $2"; else echo "FAIL    $2 (should be allowed)"; fail=1; fi; }
expect_deny() { if run "$1"; then echo "FAIL    $2 (should be denied)"; fail=1; else echo "denied  $2"; fi; }

expect_ok   "insert into suite_versions (suite_version, suite_build_id) values ('grantcheck', 'x') on conflict do nothing" "insert suite_versions"
expect_ok   "insert into cases (case_id, suite_version, dataset_kind, dataset_fingerprint) values ('grantcheck', 'grantcheck', 'eval', 'fp1:x') on conflict do nothing" "insert cases"
expect_ok   "insert into families (family_id, kind, run_id, case_id) values ('grantcheck', 'eval', 'grantcheck', 'grantcheck') on conflict do nothing" "insert families"
expect_ok   "insert into runs (run_id, case_id, family_id, harness_level, model_id) values ('grantcheck', 'grantcheck', 'grantcheck', 'a', 'stub') on conflict do nothing" "insert runs"
expect_ok   "update runs set status = 'done' where run_id = 'grantcheck'" "update runs"
expect_ok   "insert into tests (family_id, run_id, case_id, dataset_fingerprint, test_index, spec_hash, spec, status) values ('grantcheck', 'grantcheck', 'grantcheck', 'fp1:x', 999, 'sha256:x', '{}', 'rejected') on conflict do nothing" "insert tests"
expect_deny "update tests set status = 'ok' where run_id = 'grantcheck'" "update tests"
expect_deny "delete from tests where run_id = 'grantcheck'" "delete tests"
expect_ok   "insert into events (run_id, seq, kind, event) values ('grantcheck', 999, 'system', '{}') on conflict do nothing" "insert events"
expect_deny "delete from events where run_id = 'grantcheck'" "delete events"
expect_ok   "insert into holdout_looks (family_id, run_id, claim_hash, seq) values ('grantcheck', 'grantcheck', 'x', 999) on conflict do nothing" "insert holdout_looks"
expect_deny "update holdout_looks set seq = 998 where run_id = 'grantcheck'" "update holdout_looks"
expect_deny "delete from runs where run_id = 'grantcheck'" "delete runs"
expect_deny "drop table tests" "drop table"
[ "$fail" -eq 0 ] && echo "grants: all checks passed" || { echo "grants: FAILED"; exit 1; }
