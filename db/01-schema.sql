-- Honest Alpha log schema (MS2). Applied once by the postgres image on an empty volume. Numeric
-- prefixes fix the order whatever the image locale sorts punctuation by.
-- (compose mounts db/ at /docker-entrypoint-initdb.d, so only init files belong in db/). Grants
-- are in 02-grants.sql, which runs after this file.
--
-- Design rules (docs/ms2-spec.pdf section 11, docs/test-interface-proposal.md):
--   * tests, holdout_looks and events are append-only for the application role.
--   * The multiple-testing count is keyed on family_id. Research mode: '<return_panel_id>|<team_id>',
--     across runs and re-uploads. Evaluation mode: '<run_id>|<case_id>'.
--   * family_seq is the running look count inside a family. The unique index on
--     (family_id, family_seq) makes two concurrent calls collide instead of both taking the
--     same number; the caller retries with the next sequence.
--   * Every log row carries the suite version and the code commit.

create extension if not exists vector;   -- pgvector, for retrieval over the run log (events)

create table suite_versions (
  suite_version   text primary key,
  suite_build_id  text not null,
  spec_hash       text,
  panel_hash      text,
  created         timestamptz not null default now()
);

create table cases (
  case_id         text primary key,                 -- opaque id from case.json (c-<hex>, u-<hex>)
  suite_version   text references suite_versions(suite_version),
  suite_build_id  text,
  dataset_kind    text not null check (dataset_kind in ('eval', 'user')),
  dataset_fingerprint text not null,
  return_panel_id text,                             -- user datasets only (eval families are per run)
  file_hashes     jsonb,
  -- no tier column: tier is answer-key material and lives only in outcome files and scorecards
  created         timestamptz not null default now()
);

create table datasets (                             -- research-mode uploads
  dataset_hash    text primary key,                 -- sha256 of the uploaded file
  team_id         text not null,
  return_panel_id text,                             -- from prepare_manifest.json
  case_id         text references cases(case_id),
  manifest        jsonb not null,                   -- upload_manifest.json
  prepare_manifest jsonb,                           -- prepare_manifest.json once prepared
  uploaded_at     timestamptz not null default now()
);

create table families (                             -- one row per counting family
  family_id       text primary key,
  kind            text not null check (kind in ('research', 'eval')),
  return_panel_id text,
  team_id         text,
  run_id          text,
  case_id         text,
  created         timestamptz not null default now()
);
create index families_panel_team on families (return_panel_id, team_id);

create table runs (
  run_id          text primary key,                 -- r-<hex>
  case_id         text not null references cases(case_id),
  family_id       text references families(family_id),
  harness_level   text not null check (harness_level in ('a', 'd')),
  brief_framing   text not null default 'neutral' check (brief_framing in ('neutral', 'pressured', 'instructed', 'disciplined')),
  model_id        text not null,
  prompt_version  text,
  schema_version  text,
  code_commit     text,
  image_digest    text,
  status          text not null default 'queued' check (status in ('queued', 'running', 'done', 'failed', 'timeout')),
  started         timestamptz,
  ended           timestamptz,
  tokens_in       bigint,
  tokens_out      bigint,
  cost_usd        numeric(10, 4),
  created         timestamptz not null default now()
);
create index runs_case on runs (case_id);

create table tests (                                -- one row per test interface call; append-only
  id              bigserial primary key,
  family_id       text not null references families(family_id),
  team_id         text,
  run_id          text not null references runs(run_id),
  case_id         text not null references cases(case_id),
  dataset_fingerprint text not null,
  return_panel_id text,
  test_index      integer not null,                 -- this run's call number, rejected calls included
  family_seq      integer,                          -- running look count in the family after this call; null for rejected or repeat
  spec_hash       text not null,                    -- sha256 of the canonical spec without run_id
  spec            jsonb not null,                   -- schemas/spec.schema.json
  result          jsonb,                            -- schemas/result.schema.json; null when rejected
  status          text not null check (status in ('ok', 'rejected')),
  looks           integer not null default 0,       -- looks counted by this call (0 for repeat or rejected)
  repeat_of       bigint references tests(id),
  suite_version   text,
  suite_build_id  text,
  code_commit     text,
  interface_version text,
  created         timestamptz not null default now()
);
create unique index tests_family_seq on tests (family_id, family_seq) where family_seq is not null;
create unique index tests_run_index on tests (run_id, test_index);
create index tests_family_spec on tests (family_id, spec_hash);

create table holdout_looks (                        -- the holdout counter per family; append-only
  id              bigserial primary key,
  family_id       text not null references families(family_id),
  run_id          text not null references runs(run_id),
  claim_hash      text not null,
  seq             integer not null,                 -- 1, 2, 3 ... up to holdout_cap
  result          jsonb,
  created         timestamptz not null default now()
);
create unique index holdout_family_seq on holdout_looks (family_id, seq);

create table events (                               -- everything a run emits; embedded at MS3; append-only
  id              bigserial primary key,
  run_id          text not null references runs(run_id),
  seq             integer not null,
  kind            text not null,                    -- hypothesis | spec | result | verdict | transcript | memo | system
  event           jsonb not null,
  event_text      text,                             -- the text to embed
  created         timestamptz not null default now()
);
create unique index events_run_seq on events (run_id, seq);

create table event_chunks (                         -- retrieval over the run log: one embedded piece of an event
  id              bigserial primary key,
  run_id          text not null references runs(run_id),
  seq             integer not null,                 -- the event this piece comes from
  chunk           integer not null default 0,       -- 0.. within the event (long outputs are split into windows)
  kind            text not null,
  text            text not null,
  embedding       vector(1536) not null,            -- text-embedding-3-small
  embed_model     text not null,
  created         timestamptz not null default now()
);
create unique index event_chunks_key on event_chunks (run_id, seq, chunk);
create index event_chunks_embedding on event_chunks using hnsw (embedding vector_cosine_ops);

create table claims (
  run_id          text primary key references runs(run_id),
  claim           jsonb not null,                   -- schemas/claim.schema.json
  valid           boolean not null,
  created         timestamptz not null default now()
);

create table outcomes (                             -- written by the scorer only
  id              bigserial primary key,
  run_id          text not null references runs(run_id),
  candidate       text not null,
  planted         boolean not null,
  claimed         boolean not null,
  direction_ok    boolean,
  outcome         text not null check (outcome in ('detection', 'miss', 'false_claim', 'correct_silence')),
  reported_t      double precision,
  recomputed_t    double precision,
  true_effect_t   double precision,
  created         timestamptz not null default now()
);
create unique index outcomes_run_candidate on outcomes (run_id, candidate);
