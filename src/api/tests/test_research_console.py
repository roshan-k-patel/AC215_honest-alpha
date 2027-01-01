"""The research console at /console.html, and the yellow copy inside each yellow archive."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import ARCHIVE_DIR, STATIC_DIR, create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]
YELLOW = ("yellow", "yellow-centered")


@pytest.fixture()
def client(tmp_path):
    s = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "research-console-test")
    return TestClient(create_app(s, registry=MemoryRegistry()))


def assets(page):
    return re.findall(r'(?:href|src)="(/static/research/[^"?]+)\?v=[0-9a-f]{10}"', page)


def test_console_address_serves_the_research_console(client):
    page = client.get("/console.html")
    assert page.status_code == 200 and "Research console" in page.text and 'content="noindex"' in page.text
    assert assets(page.text) == ["/static/research/app.css", "/static/research/theme-blue.css", "/static/research/console.js"]
    for a in assets(page.text):
        assert client.get(a).status_code == 200, a
    assert 'href="#/new"' in page.text and 'href="/docs/"' in page.text and "data-docs" not in page.text
    # the keyboard-driven console keeps its own address, and the research console links to it for the benchmark
    assert "/static/console2.js" in client.get("/console2.html").text
    assert "/console2.html#/benchmark" in client.get("/static/research/console.js").text


@pytest.mark.parametrize("design", YELLOW)
def test_a_yellow_archive_has_its_own_console(client, design):
    base = f"/archive/{design}/"
    page = client.get(base + "console.html")
    assert page.status_code == 200 and 'content="noindex"' in page.text
    assert "/static/research/theme-yellow.css" in assets(page.text) and "/static/research/theme-blue.css" not in assets(page.text)
    assert 'data-docs="docs/"' in page.text and 'class="brand" href="./"' in page.text
    for name in ("index.html", "problem.html"):
        text = (ARCHIVE_DIR / design / name).read_text()
        assert 'href="console.html"' in text and 'href="/console.html"' not in text, name
    assert client.get(base + "docs/").status_code == 200


def test_the_console_reads_its_figures_from_the_server():
    """The page formats recorded values. It holds no formula for the bar and no fixed bar values."""
    js = (STATIC_DIR / "research" / "console.js").read_text()
    for banned in ("normInv", "barAt", "1.645", "1.96", "Math.sqrt", "Math.log"):
        assert banned not in js, banned
    for path in ("/capabilities", "/datasets", "/runs", "/log?kind=research", "/ask"):
        assert path in js, path


def test_console_copy_follows_the_writing_rules():
    files = [STATIC_DIR / "research.html", *sorted((STATIC_DIR / "research").iterdir()), *(ARCHIVE_DIR / d / "console.html" for d in YELLOW)]
    for f in files:
        text = f.read_text().lower()
        for phrase in (", not ", "; not ", "genuinely", "actually matter", "rather than"):
            assert phrase not in text, f"{f.name}: {phrase!r}"


def test_every_log_in_link_opens_a_console():
    """Log in goes to the research console: the shared one, or the yellow archive's own copy."""
    pages = [p for p in STATIC_DIR.rglob("*.html")]
    links = [(p, href) for p in pages for href in re.findall(r'href="([^"]+)"[^>]*>Log in</a>', p.read_text())]
    assert len(links) > 100
    for page, href in links:
        assert href in ("/console.html", "console.html", "../console.html"), f"{page}: {href}"
    assert 'href="/console.html">Log in</a>' in (ROOT / "scripts" / "build_docs.py").read_text()


def test_the_console_has_one_new_investigation_button():
    """The sidebar carries it on every page. The Investigations page does not repeat it."""
    pages = [STATIC_DIR / "research.html", *(ARCHIVE_DIR / d / "console.html" for d in YELLOW)]
    for page in pages:
        assert page.read_text().count(">New investigation</a>") == 1, page
    js = (STATIC_DIR / "research" / "console.js").read_text()
    assert "New investigation</a>" not in js


def test_new_investigation_asks_to_log_in_first():
    """Every way into the upload form goes through the router, and the router asks for the access code first."""
    js = (STATIC_DIR / "research" / "console.js").read_text()
    assert "<h2>Log in</h2>" in js and "<h2>Access code</h2>" not in js
    assert "fetch('/access'" in js, "the code is checked against the server before the form opens"
    guard = js[js.index("async function render()"):]
    guard = guard[:guard.index("clearTimeout(S.poll)")]
    assert "route.parts[0] === 'new'" in guard and "await login()" in guard, "the upload form opens before login"
