"""Against a real Postgres with the schema and the application role, when TEST_DATABASE_URL is
set (make ti-test-db exports it from the running compose stack). Skipped otherwise."""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import PostgresLog
from tests.test_service import _case, _spec

REPO = Path(__file__).resolve().parents[3]
URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")


def test_postgres_log_counts_and_repeats(tmp_path):
    import uuid

    root = tmp_path / "cases"
    cid = "c-" + uuid.uuid4().hex[:10]
    _case(root, cid)
    s = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=URL, team_id="team-t")
    log = PostgresLog(URL)
    client = TestClient(create_app(s, log))
    run = "r-" + uuid.uuid4().hex[:8]
    a = client.post("/tests", json=_spec(case=cid, run=run, variables=("V1", "V2"))).json()
    b = client.post("/tests", json=_spec(case=cid, run=run, variables=("V1", "V2"))).json()
    c = client.post("/tests", json=_spec(case=cid, run=run, variables=("V3",))).json()
    assert a["looks_so_far"] == 2 and b["repeat_of"] is not None and b["looks_this_call"] == 0 and c["looks_so_far"] == 3
    rej = client.post("/tests", json=_spec(case=cid, run=run, variables=("V9",)))
    assert rej.status_code == 422
    conn = log._connect()
    rows = conn.execute("select status, looks, family_seq from tests where run_id = %s order by id", (run,)).fetchall()
    assert rows == [("ok", 2, 2), ("ok", 0, None), ("ok", 1, 3), ("rejected", 0, None)]
    # append-only: the application role cannot touch what it wrote
    import psycopg

    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with conn.transaction():
            conn.execute("delete from tests where run_id = %s", (run,))
    conn.rollback()


def test_status_read_does_not_hide_subsequent_writes(tmp_path):
    """An API/other worker must see a test immediately after its HTTP response.

    Reproduce the presentation sequence: read the family count before testing.
    Looking only through the writer's connection masks an uncommitted outer txn.
    """
    import uuid
    import psycopg

    root = tmp_path / "cases"
    cid = "c-" + uuid.uuid4().hex[:10]
    run = "r-" + uuid.uuid4().hex[:10]
    _case(root, cid)
    settings = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=URL, team_id="team-t")
    log = PostgresLog(URL)
    app = create_app(settings, log)
    # Same service worker/connection for the status read and following writes.
    service = app.state.service
    family = f"{run}|{cid}"
    assert service.family_status(family)["looks_so_far"] == 0
    result = service.run(_spec(case=cid, run=run, variables=("V1", "V2")))
    assert result.status_code == 200
    with psycopg.connect(URL, autocommit=True) as observer:
        assert observer.execute("select max(family_seq) from tests where family_id = %s", (family,)).fetchone()[0] == 2
    assert service.family_status(family)["looks_so_far"] == 2
    repeated = service.run(_spec(case=cid, run=run, variables=("V2", "V1")))
    assert repeated.body["looks_this_call"] == 0
    with psycopg.connect(URL, autocommit=True) as observer:
        assert observer.execute("select count(*) from tests where family_id = %s", (family,)).fetchone()[0] == 2
