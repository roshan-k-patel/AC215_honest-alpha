"""The registry: what the API writes to and reads from Postgres through the application role
(db/schema_grants.sql: insert on cases, datasets, families; update on datasets; select on
everything). Two backends with one interface, as in the test interface's log: Postgres through
psycopg 3, and an in-memory registry for unit tests.

Registering a prepared upload writes three rows in one transaction: the `cases` row for the
prepared case, the `datasets` row for the upload, and the research family
'<return_panel_id>|<team_id>'. Every insert is idempotent (`on conflict do nothing`, or an
update of the manifests for a re-upload of the same file).

TODO (docs/test-interface-proposal.md, "The family is the return panel"): two uploads whose
return panel ids differ should join one family when they share at least family_join_threshold
(0.5) of their firm-month-return triples. At MS2 exact return_panel_id equality is enough; the
join check against the team's existing panels goes here when it lands.
"""

from __future__ import annotations

import threading

import datetime as dt
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class CaseRow:
    case_id: str
    dataset_kind: str                 # 'user' for every case the API registers
    dataset_fingerprint: str
    return_panel_id: str | None


@dataclass
class DatasetRow:
    dataset_hash: str
    team_id: str
    return_panel_id: str | None
    case_id: str
    manifest: dict
    prepare_manifest: dict | None
    uploaded_at: str | None = None


@dataclass
class FamilyRow:
    family_id: str
    kind: str                         # research | eval
    return_panel_id: str | None
    team_id: str | None
    run_id: str | None = None
    case_id: str | None = None


class Registry(Protocol):
    def register_dataset(self, case: CaseRow, dataset: DatasetRow, family: FamilyRow) -> None: ...
    def list_datasets(self) -> list[dict]: ...
    def list_cases(self) -> list[dict]: ...
    def list_runs(self) -> list[dict]: ...
    def run_tests(self, run_id: str) -> list[dict]: ...
    def recent_tests(self, limit: int = 50) -> list[dict]: ...
    def tests_by_family(self, limit_groups: int = 50, kind: str | None = None) -> list[dict]: ...
    def family_tests(self, family_id: str) -> list[dict]: ...
    def table_counts(self) -> dict: ...
    def list_suite_versions(self) -> dict[str, str]: ...
    def ping(self) -> bool: ...


RUN_FIELDS = ("run_id", "case_id", "family_id", "harness_level", "brief_framing", "model_id", "status",
              "started", "ended", "code_commit")
TEST_FIELDS = ("id", "family_id", "run_id", "case_id", "test_index", "family_seq", "spec_hash", "spec", "result",
               "status", "looks", "repeat_of", "created")


def family_id_for(return_panel_id: str, team_id: str) -> str:
    return f"{return_panel_id}|{team_id}"


RESEARCH_PREFIX = "rp1:"     # a research family id starts with the return panel id; an evaluation family with a run id


def is_research_family(family_id: str | None) -> bool:
    return bool(family_id) and family_id.startswith(RESEARCH_PREFIX)


# ---------------------------------------------------------------- memory (tests)
@dataclass
class MemoryRegistry:
    cases: dict[str, dict] = field(default_factory=dict)
    datasets: dict[str, dict] = field(default_factory=dict)
    families: dict[str, dict] = field(default_factory=dict)
    runs: dict[str, dict] = field(default_factory=dict)
    tests: list[dict] = field(default_factory=list)
    suite_versions: dict[str, str] = field(default_factory=dict)   # suite_build_id -> version

    def register_dataset(self, case: CaseRow, dataset: DatasetRow, family: FamilyRow) -> None:
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        self.cases.setdefault(case.case_id, {**case.__dict__, "created": now})
        old = self.datasets.get(dataset.dataset_hash)
        row = {**dataset.__dict__, "uploaded_at": dataset.uploaded_at or (old or {}).get("uploaded_at") or now}
        self.datasets[dataset.dataset_hash] = row
        self.families.setdefault(family.family_id, {**family.__dict__, "created": now})

    def list_datasets(self) -> list[dict]:
        return sorted(self.datasets.values(), key=lambda r: r["uploaded_at"], reverse=True)

    def list_cases(self) -> list[dict]:
        return sorted(self.cases.values(), key=lambda r: r["case_id"])

    def list_runs(self) -> list[dict]:
        return sorted(self.runs.values(), key=lambda r: r["run_id"])

    def run_tests(self, run_id: str) -> list[dict]:
        return [t for t in self.tests if t.get("run_id") == run_id]

    def recent_tests(self, limit: int = 50) -> list[dict]:
        return list(reversed(self.tests))[:limit]

    def tests_by_family(self, limit_groups: int = 50, kind: str | None = None) -> list[dict]:
        fams: dict = {}                                   # most recent first; a dict keeps the order and tests membership fast
        for t in reversed(self.tests):
            fam = t.get("family_id")
            if kind in ("research", "eval") and is_research_family(fam) != (kind == "research"):
                continue
            fams.setdefault(fam, None)
        keep = set(list(fams)[:limit_groups])
        return [t for t in self.tests if t.get("family_id") in keep]

    def family_tests(self, family_id: str) -> list[dict]:
        return [t for t in self.tests if t.get("family_id") == family_id]

    def table_counts(self) -> dict:
        return {"datasets": len(self.datasets), "cases": len(self.cases), "families": len(self.families), "runs": 0,
                "tests": len(self.tests), "holdout_looks": 0, "events": 0, "event_chunks": 0, "claims": 0, "outcomes": 0}

    def list_suite_versions(self) -> dict[str, str]:
        return dict(self.suite_versions)

    def ping(self) -> bool:
        return True


# ---------------------------------------------------------------- postgres
class PostgresRegistry:
    """psycopg 3. One connection, reopened if it drops; a registration is one transaction.
    A lock serialises use of the connection: the API serves sync endpoints from a thread pool and a
    page fires several requests at once, and one psycopg connection cannot nest transactions."""

    def __init__(self, url: str) -> None:
        import psycopg  # noqa: F401  (an import error surfaces at startup, by design)

        self.url = url
        self._conn = None
        self._lock = threading.Lock()

    def _connect(self):
        import psycopg
        from psycopg.rows import dict_row

        if self._conn is None or self._conn.closed:
            self._conn = psycopg.connect(self.url, autocommit=False, row_factory=dict_row)
        return self._conn

    def register_dataset(self, case: CaseRow, dataset: DatasetRow, family: FamilyRow) -> None:
        from psycopg.types.json import Jsonb

        with self._lock, self._connect().transaction():
            c = self._conn
            c.execute("insert into cases (case_id, dataset_kind, dataset_fingerprint, return_panel_id) "
                      "values (%s, %s, %s, %s) on conflict do nothing",
                      (case.case_id, case.dataset_kind, case.dataset_fingerprint, case.return_panel_id))
            c.execute("insert into datasets (dataset_hash, team_id, return_panel_id, case_id, manifest, prepare_manifest) "
                      "values (%s, %s, %s, %s, %s, %s) "
                      "on conflict (dataset_hash) do update set return_panel_id = excluded.return_panel_id, "
                      "case_id = excluded.case_id, manifest = excluded.manifest, prepare_manifest = excluded.prepare_manifest",
                      (dataset.dataset_hash, dataset.team_id, dataset.return_panel_id, dataset.case_id,
                       Jsonb(dataset.manifest), Jsonb(dataset.prepare_manifest) if dataset.prepare_manifest is not None else None))
            c.execute("insert into families (family_id, kind, return_panel_id, team_id, run_id, case_id) "
                      "values (%s, %s, %s, %s, %s, %s) on conflict do nothing",
                      (family.family_id, family.kind, family.return_panel_id, family.team_id, family.run_id, family.case_id))

    def _select(self, sql: str, params: tuple = ()) -> list[dict]:
        with self._lock:
            c = self._connect()
            with c.transaction():
                return [_plain(r) for r in c.execute(sql, params).fetchall()]

    def list_datasets(self) -> list[dict]:
        return self._select("select dataset_hash, team_id, return_panel_id, case_id, manifest, prepare_manifest, uploaded_at "
                            "from datasets order by uploaded_at desc")

    def list_cases(self) -> list[dict]:
        return self._select("select case_id, suite_version, suite_build_id, dataset_kind, dataset_fingerprint, return_panel_id, created "
                            "from cases order by case_id")

    def list_runs(self) -> list[dict]:
        return self._select(f"select {', '.join(RUN_FIELDS)} from runs order by created")

    def run_tests(self, run_id: str) -> list[dict]:
        return self._select(f"select {', '.join(TEST_FIELDS)} from tests where run_id = %s order by test_index", (run_id,))

    def recent_tests(self, limit: int = 50) -> list[dict]:
        return self._select(f"select {', '.join(TEST_FIELDS)} from tests order by id desc limit %s", (limit,))

    def tests_by_family(self, limit_groups: int = 50, kind: str | None = None) -> list[dict]:
        # the kind filter sits inside the grouping query, so asking for the research groups does not
        # read the evaluation rows (hundreds of families after a suite run)
        where = {"research": "where family_id like %s ", "eval": "where family_id not like %s "}.get(kind or "", "")
        params = ((RESEARCH_PREFIX + "%",) if where else ()) + (limit_groups,)
        return self._select(
            f"select {', '.join('t.' + f for f in TEST_FIELDS)} from tests t join (select family_id, max(id) as last_id from tests "
            f"{where}group by family_id order by last_id desc limit %s) g on g.family_id = t.family_id order by t.family_id, t.id", params)

    def family_tests(self, family_id: str) -> list[dict]:
        return self._select(f"select {', '.join(TEST_FIELDS)} from tests where family_id = %s order by id", (family_id,))

    def table_counts(self) -> dict:
        tables = ("datasets", "cases", "families", "runs", "tests", "holdout_looks", "events", "event_chunks", "claims", "outcomes")
        rows = self._select(" union all ".join(f"select '{t}' as t, count(*) as n from {t}" for t in tables))
        return {r["t"]: r["n"] for r in rows}

    def list_suite_versions(self) -> dict[str, str]:
        try:
            return {r["suite_build_id"]: r["suite_version"] for r in self._select("select suite_version, suite_build_id from suite_versions")}
        except Exception:  # noqa: BLE001
            return {}

    def ping(self) -> bool:
        try:
            self._select("select 1")
            return True
        except Exception:  # noqa: BLE001
            return False


def _plain(row: dict) -> dict:
    """Datetimes to ISO strings so a row serialises as JSON."""
    return {k: (v.isoformat() if isinstance(v, (dt.datetime, dt.date)) else v) for k, v in row.items()}


def make_registry(database_url: str | None) -> Any:
    return PostgresRegistry(database_url) if database_url else MemoryRegistry()
