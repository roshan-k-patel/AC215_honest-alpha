"""Earlier designs of the public pages stay reachable at /archive/<name>/: the landing page, the problem page and the
docs of each, with links that stay inside the design."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import ARCHIVE_DIR, DOCS_DIR, create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]
DESIGNS = ("classic", "yellow", "yellow-centered")


@pytest.fixture()
def client(tmp_path):
    s = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "archive-test")
    return TestClient(create_app(s, registry=MemoryRegistry()))


def test_the_default_pages_are_the_current_design(client):
    for path in ("/", "/problem.html", "/docs/"):
        page = client.get(path)
        assert page.status_code == 200 and "Bricolage+Grotesque" in page.text, path
        assert "noindex" not in page.text and "[test" not in page.text, path


@pytest.mark.parametrize("design", DESIGNS)
def test_an_archived_design_serves_its_three_pages(client, design):
    for path in ("", "problem.html", "docs/", "docs/quickstart.html", "docs/docs.css", "docs/docs.js"):
        assert client.get(f"/archive/{design}/{path}").status_code == 200, path
    for bare in (f"/archive/{design}", f"/archive/{design}/docs"):
        hop = client.get(bare, follow_redirects=False)
        assert hop.status_code == 307 and hop.headers["location"] == bare + "/"       # relative, so it survives the HTTPS gateway
    assert client.get("/archive/nope").status_code == 404
    assert client.get("/archive/nope/docs").status_code == 404
    assert {p.name for p in (ARCHIVE_DIR / design / "docs").glob("*.html")} == {p.name for p in DOCS_DIR.glob("*.html")}


@pytest.mark.parametrize("design", DESIGNS)
def test_links_in_an_archived_design_stay_inside_it(client, design):
    """A link to the landing page, the problem page or the docs goes to this design's copy. The app's own pages are shared."""
    shared = {"/workspace.html", "/console.html", "/api-reference", "/llms.txt"}
    folder = ARCHIVE_DIR / design
    for page in [folder / "index.html", folder / "problem.html", *sorted((folder / "docs").glob("*.html"))]:
        text = page.read_text()
        assert '<meta name="robots" content="noindex">' in text and "[test" not in text, page.name
        base = f"/archive/{design}/" + ("docs/" if page.parent.name == "docs" else "")
        for href in set(re.findall(r'href="([^"]+)"', text)):
            if href.startswith(("http://", "https://", "data:", "#")) or href in shared or re.fullmatch(r"/docs/[a-z0-9-]+\.md", href):
                continue
            assert not href.startswith("/"), f"{page.name}: {href} leaves the design"
            target = href.split("#")[0].split("?")[0]
            assert client.get(base + target).status_code == 200, f"{page.name}: {href}"
