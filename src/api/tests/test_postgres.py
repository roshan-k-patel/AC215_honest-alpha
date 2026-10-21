"""Against a real Postgres with the schema and the application role, when TEST_DATABASE_URL is
set (for example the compose stack on localhost:5432 as the app role). Skipped otherwise."""

import os
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import PostgresRegistry
from tests.test_api import SAMPLE, _files

REPO = Path(__file__).resolve().parents[3]
URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL not set")


def test_upload_registers_rows(tmp_path):
    team = "team-test-" + uuid.uuid4().hex[:8]
    s = Settings(data_dir=tmp_path / "data", specs_dir=REPO / "specs", schemas_dir=REPO / "schemas",
                 database_url=URL, team_id=team)
    reg = PostgresRegistry(URL)
    client = TestClient(create_app(s, reg))
    r = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert r.status_code == 201, r.text
    body = r.json()
    h, cid, rp = body["dataset_hash"], body["dataset_id"], body["return_panel_id"]

    conn = reg._connect()
    ds = conn.execute("select team_id, case_id, return_panel_id, manifest, prepare_manifest from datasets where dataset_hash = %s", (h,)).fetchone()
    assert ds["case_id"] == cid and ds["return_panel_id"] == rp and ds["manifest"]["dataset_hash"] == h
    assert ds["prepare_manifest"]["dataset_id"] == cid
    case = conn.execute("select dataset_kind, dataset_fingerprint from cases where case_id = %s", (cid,)).fetchone()
    assert case["dataset_kind"] == "user" and case["dataset_fingerprint"] == body["dataset_fingerprint"]
    fam = conn.execute("select kind, team_id from families where family_id = %s", (f"{rp}|{team}",)).fetchone()
    assert fam["kind"] == "research" and fam["team_id"] == team
    conn.rollback()

    # the same file again: 200, no new rows
    again = client.post("/datasets", files=_files(SAMPLE / "panel.csv"))
    assert again.status_code == 200 and again.json()["existing"] is True
    n = conn.execute("select count(*) as n from datasets where dataset_hash = %s", (h,)).fetchone()["n"]
    assert n == 1
    conn.rollback()
    assert any(d["dataset_hash"] == h for d in client.get("/datasets").json())
    assert any(c["case_id"] == cid for c in client.get("/cases").json())
