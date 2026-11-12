-- Application role and grants. Runs after schema.sql (alphabetical order in
-- /docker-entrypoint-initdb.d), once, on an empty volume. Plain SQL on purpose: bind-mounted
-- shell scripts are not reliably executable inside Docker Desktop. The role name and password
-- come from the container environment (set by compose from .env) through psql's \getenv.
--
-- The application role (test_interface, api, orchestrator) may read everything and insert
-- everywhere, may update run, dataset, case and claim rows, and may never update or delete a
-- row in tests, holdout_looks or events. The superuser (POSTGRES_USER) is for migrations only.
\getenv app_user APP_DB_USER
\getenv app_password APP_DB_PASSWORD
\getenv db POSTGRES_DB
create role :"app_user" login password :'app_password';
grant connect on database :"db" to :"app_user";
grant usage on schema public to :"app_user";
grant select on all tables in schema public to :"app_user";
grant usage, select on all sequences in schema public to :"app_user";
grant insert on suite_versions, cases, datasets, families, runs, tests, holdout_looks, events, event_chunks, claims, outcomes to :"app_user";
grant update on runs, datasets, cases, claims to :"app_user";
-- no update or delete on tests, holdout_looks, events, event_chunks (append-only); no delete anywhere
\echo schema_grants: application role created; tests, holdout_looks and events are append-only for it
