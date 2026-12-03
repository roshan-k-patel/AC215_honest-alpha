-- Additive migration, safe to apply to existing volumes as the database owner.
-- Reservations use the existing append-only holdout_looks table. Completion is
-- another append-only row, never an UPDATE to the reservation.
create table if not exists holdout_results (
  holdout_id bigint primary key references holdout_looks(id),
  result jsonb not null check (result->>'state' in ('completed', 'failed')),
  created timestamptz not null default now()
);
\getenv app_user APP_DB_USER
grant select, insert on holdout_results to :"app_user";
