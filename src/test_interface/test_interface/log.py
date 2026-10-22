"""The test log. One row per call, written before the result is returned; if the write fails,
no result is returned (fail closed). Two backends with one interface: Postgres through the
application role (insert and select only on `tests`, db/schema_grants.sql), and an in-memory
log for unit tests.

Concurrency: a call takes an exclusive lock on its family for the duration of count -> compute
-> insert, so two concurrent calls on one family get consecutive sequence numbers. Postgres: a
transaction-scoped advisory lock keyed on the family id (needs no table privilege); the unique
index on (family_id, family_seq) is the backstop."""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Protocol


@dataclass
class TestRow:
    family_id: str
    team_id: str | None
    run_id: str
    case_id: str
    dataset_fingerprint: str
    return_panel_id: str | None
    test_index: int
    family_seq: int | None
    spec_hash: str
    spec: dict
    result: dict | None
    status: str                       # ok | rejected
    looks: int
    repeat_of: int | None
    suite_version: str | None
    suite_build_id: str | None
    code_commit: str | None
    interface_version: str
    id: int | None = None


@dataclass
class FamilyInfo:
    family_id: str
    kind: str
    return_panel_id: str | None
    team_id: str | None
    run_id: str | None
    case_id: str | None


class TestLog(Protocol):
    def ensure_context(self, fam: FamilyInfo, case_meta: dict, run_id: str) -> None: ...
    @contextmanager
    def family_lock(self, family_id: str) -> Iterator[Any]: ...
    def family_count(self, family_id: str) -> int: ...
    def find_repeat(self, family_id: str, spec_hash: str) -> TestRow | None: ...
    def run_test_index(self, run_id: str) -> int: ...
    def run_looks(self, run_id: str) -> int: ...
    def insert(self, row: TestRow) -> int: ...
    def holdout_looks(self, family_id: str) -> int: ...


# ---------------------------------------------------------------- memory (tests)
class MemoryLog:
    def __init__(self) -> None:
        self.rows: list[TestRow] = []
        self.families: dict[str, FamilyInfo] = {}
        self._locks: dict[str, threading.Lock] = {}
        self._guard = threading.Lock()

    def ensure_context(self, fam: FamilyInfo, case_meta: dict, run_id: str) -> None:
        self.families.setdefault(fam.family_id, fam)

    @contextmanager
    def family_lock(self, family_id: str):
        with self._guard:
            lock = self._locks.setdefault(family_id, threading.Lock())
        with lock:
            yield None

    def family_count(self, family_id: str) -> int:
        return max((r.family_seq for r in self.rows if r.family_id == family_id and r.family_seq is not None), default=0)

    def find_repeat(self, family_id: str, spec_hash: str) -> TestRow | None:
        for r in self.rows:
            if r.family_id == family_id and r.spec_hash == spec_hash and r.status == "ok":
                return r
        return None

    def run_test_index(self, run_id: str) -> int:
        return sum(r.run_id == run_id for r in self.rows) + 1

    def run_looks(self, run_id: str) -> int:
        return sum(r.looks for r in self.rows if r.run_id == run_id)

    def insert(self, row: TestRow) -> int:
        row.id = len(self.rows) + 1
        self.rows.append(row)
        return row.id

    def holdout_looks(self, family_id: str) -> int:
        return 0


# ---------------------------------------------------------------- postgres
class PostgresLog:
    """psycopg 3. A connection per thread; explicit transactions wrap each write.

    Standalone status reads must not start an implicit outer transaction: otherwise
    later family_lock blocks become savepoints and never commit their test rows.
    """

    def __init__(self, url: str) -> None:
        import psycopg  # noqa: F401  (import error surfaces at startup, by design)

        self.url = url
        self._local = threading.local()

    def _connect(self):
        import psycopg

        conn = getattr(self._local, "conn", None)
        if conn is None or conn.closed:
            conn = psycopg.connect(self.url, autocommit=True)
            self._local.conn = conn
        return conn

    def ensure_context(self, fam: FamilyInfo, case_meta: dict, run_id: str) -> None:
        c = self._connect()
        with c.transaction():
            sv, sb = case_meta.get("suite_version"), case_meta.get("suite_build_id")
            if sv:
                c.execute("insert into suite_versions (suite_version, suite_build_id) values (%s, %s) on conflict do nothing", (sv, sb))
            c.execute("insert into cases (case_id, suite_version, suite_build_id, dataset_kind, dataset_fingerprint, return_panel_id) "
                      "values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
                      (case_meta["case_id"], sv, sb, "user" if case_meta.get("dataset_kind") == "user" else "eval",
                       case_meta["dataset_fingerprint"], case_meta.get("return_panel_id")))
            c.execute("insert into families (family_id, kind, return_panel_id, team_id, run_id, case_id) values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
                      (fam.family_id, fam.kind, fam.return_panel_id, fam.team_id, fam.run_id, fam.case_id))
            # a run row is normally created by the orchestrator; at MS2 the interface creates a minimal one
            c.execute("insert into runs (run_id, case_id, family_id, harness_level, model_id, status) values (%s, %s, %s, 'd', 'unknown', 'running') on conflict do nothing",
                      (run_id, case_meta["case_id"], fam.family_id))

    @contextmanager
    def family_lock(self, family_id: str):
        c = self._connect()
        with c.transaction():
            c.execute("select pg_advisory_xact_lock(hashtext(%s))", (family_id,))
            yield c   # the transaction, and the lock, end when the block exits

    def family_count(self, family_id: str) -> int:
        row = self._connect().execute("select coalesce(max(family_seq), 0) from tests where family_id = %s", (family_id,)).fetchone()
        return int(row[0])

    def find_repeat(self, family_id: str, spec_hash: str) -> TestRow | None:
        r = self._connect().execute(
            "select id, run_id, test_index, family_seq, spec, result, looks from tests "
            "where family_id = %s and spec_hash = %s and status = 'ok' order by id limit 1", (family_id, spec_hash)).fetchone()
        if not r:
            return None
        return TestRow(family_id=family_id, team_id=None, run_id=r[1], case_id="", dataset_fingerprint="", return_panel_id=None,
                       test_index=r[2], family_seq=r[3], spec_hash=spec_hash, spec=r[4], result=r[5], status="ok", looks=r[6],
                       repeat_of=None, suite_version=None, suite_build_id=None, code_commit=None, interface_version="", id=r[0])

    def run_test_index(self, run_id: str) -> int:
        return int(self._connect().execute("select count(*) from tests where run_id = %s", (run_id,)).fetchone()[0]) + 1

    def run_looks(self, run_id: str) -> int:
        return int(self._connect().execute("select coalesce(sum(looks), 0) from tests where run_id = %s", (run_id,)).fetchone()[0])

    def insert(self, row: TestRow) -> int:
        from psycopg.types.json import Jsonb

        r = self._connect().execute(
            "insert into tests (family_id, team_id, run_id, case_id, dataset_fingerprint, return_panel_id, test_index, family_seq, "
            "spec_hash, spec, result, status, looks, repeat_of, suite_version, suite_build_id, code_commit, interface_version) "
            "values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) returning id",
            (row.family_id, row.team_id, row.run_id, row.case_id, row.dataset_fingerprint, row.return_panel_id, row.test_index,
             row.family_seq, row.spec_hash, Jsonb(row.spec), Jsonb(row.result) if row.result is not None else None, row.status,
             row.looks, row.repeat_of, row.suite_version, row.suite_build_id, row.code_commit, row.interface_version)).fetchone()
        row.id = int(r[0])
        return row.id

    def holdout_looks(self, family_id: str) -> int:
        return int(self._connect().execute("select count(*) from holdout_looks where family_id = %s", (family_id,)).fetchone()[0])


def make_log(database_url: str | None) -> TestLog:
    return PostgresLog(database_url) if database_url else MemoryLog()


def row_to_json(row: TestRow) -> str:
    return json.dumps(row.__dict__, default=str)
