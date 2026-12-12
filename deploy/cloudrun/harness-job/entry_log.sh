#!/usr/bin/env bash
# Cloud Run entry for the log. Fresh passwords every start; the application role's password goes to
# /dbsecret, which only this container and the test interface mount. When the harness raises its
# flag, the log tables are written to the mounted bucket and a second flag tells the harness so.
set -euo pipefail
SIGNAL=${SIGNAL_DIR:-/signal}/done
EXPORT=${EXPORT_DIR:-/export}/${CLOUD_RUN_EXECUTION:-local}/task-${CLOUD_RUN_TASK_INDEX:-0}
rand() { head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32; }
export POSTGRES_PASSWORD=$(rand)
export APP_DB_PASSWORD=$(rand)
mkdir -p /dbsecret
printf '%s' "$APP_DB_PASSWORD" > /dbsecret/app_password
chmod 644 /dbsecret/app_password

docker-entrypoint.sh postgres &
PG=$!
while [ ! -f "$SIGNAL" ]; do
  kill -0 "$PG" 2>/dev/null || { echo "postgres stopped before the harness finished"; exit 1; }
  sleep 1
done

mkdir -p "$EXPORT"
for table in tests families runs events; do
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
    -c "\\copy (select * from $table) to '$EXPORT/$table.csv' with (format csv, header)" || echo "could not export $table"
done
# proof of the append-only grant, recorded with the log: the application role tries to change a row
PGPASSWORD=$APP_DB_PASSWORD psql -h localhost -U "$APP_DB_USER" -d "$POSTGRES_DB" \
  -c "update tests set status = status" > "$EXPORT/append_only_check.txt" 2>&1 || true
echo "log exported to $EXPORT: $(ls "$EXPORT" | tr '\n' ' ')"
touch "$(dirname "$SIGNAL")/exported"
# Keep serving: a container that stops would end the task for the others. The task ends when the
# harness container exits, which it does once it has seen the flag above.
wait "$PG" || true
