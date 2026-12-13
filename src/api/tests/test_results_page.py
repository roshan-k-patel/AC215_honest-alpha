"""The results dashboard: the page is served, and its data file holds tier-level counts only."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]


def client(tmp_path):
    s = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "results-test")
    return TestClient(create_app(s, registry=MemoryRegistry()))


def test_results_page_is_served(tmp_path):
    r = client(tmp_path).get("/results.html")
    assert r.status_code == 200
    assert "Results dashboard" in r.text and "/static/results.js" in r.text


def test_dashboard_data_is_served_and_has_no_case_level_content(tmp_path):
    r = client(tmp_path).get("/static/data/ms3_results.json")
    assert r.status_code == 200
    data = json.loads(r.text)
    assert {"rows", "comparisons", "models", "arms", "groups", "experiments"} <= set(data)
    assert {row["experiment"] for row in data["rows"]} >= {"confirmation"}
    assert not re.search(r"c-[0-9a-f]{10}", r.text), "a case id is in the dashboard data"
    assert not re.search(r'"V\d{1,2}"', r.text), "a candidate variable name is in the dashboard data"
    for row in data["rows"]:
        assert 0 <= row["false_k"] <= row["valid"] <= row["cases"]
        assert row["found_k"] is None or 0 <= row["found_k"] <= row["valid"]


def test_workspace_has_one_primary_research_navigation(tmp_path):
    home = client(tmp_path).get("/workspace.html").text
    assert 'href="#evaluation"' in home
    assert 'href="/console.html"' not in home
    assert 'href="/results.html"' not in home


def test_historical_console_remains_accessible_by_direct_url(tmp_path):
    c = client(tmp_path)
    page = c.get("/console.html")
    assert page.status_code == 200 and "research console" in page.text.lower()
    assert "classic" not in page.text.lower() and "classic" not in c.get("/static/console.js").text.lower(), "the console still offers the classic workspace"
    for asset in ("/static/console.js", "/static/console.css", "/static/logo.svg"):
        assert c.get(asset).status_code == 200
    looks = c.get("/console-looks.html")
    assert looks.status_code == 200 and "Pick a look" in looks.text
    lines = [ln for ln in c.get("/static/console-looks.js").text.splitlines() if re.search(r"id: '[a-z]+'", ln)]
    listed = [re.search(r"id: '([a-z]+)'", ln).group(1) for ln in lines if "v2: true" not in ln]
    v2_only = [re.search(r"id: '([a-z]+)'", ln).group(1) for ln in lines if "v2: true" in ln]
    css = c.get("/static/console.css").text
    assert len(listed) >= 10 and all(f'[data-look="{i}"]' in css for i in listed if i != "amber"), "a look has no styles"
    # a look for version 2 only has its styles in console2.css, and the first console's stylesheet does not know it
    css2 = c.get("/static/console2.css").text
    assert len(v2_only) == 30 and all(f'[data-look="{i}"]' in css2 and f'[data-look="{i}"]' not in css for i in v2_only), "a v2 look has no styles"
    home = c.get("/workspace.html")
    assert home.status_code == 200 and "Evidence before conviction" in home.text and 'href="#overview"' in home.text


def test_pages_are_revalidated_so_a_new_deploy_shows_at_once(tmp_path):
    c = client(tmp_path)
    for page in ("/console.html", "/console-v1.html", "/console-looks.html", "/results.html"):
        assert c.get(page).headers.get("cache-control") == "no-cache", page
