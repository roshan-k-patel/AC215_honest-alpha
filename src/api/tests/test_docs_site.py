"""The public docs at /docs: every page is served as HTML and as Markdown, the links between pages land,
the built pages match their sources, and nothing private or off-style is in them."""
import hashlib
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import DOCS_DIR, create_app
from api.config import Settings
from api.db import MemoryRegistry

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "docs/site"
NAV = json.loads((SITE / "nav.json").read_text()) if SITE.is_dir() else []
PAGES = [(slug, title) for group in NAV for slug, title in group["pages"]]


@pytest.fixture()
def client(tmp_path):
    s = Settings(tmp_path, ROOT / "specs", ROOT / "schemas", None, "docs-test")
    return TestClient(create_app(s, registry=MemoryRegistry()))


def test_the_written_docs_and_the_generated_reference_have_their_own_addresses(client):
    home = client.get("/docs/")
    assert home.status_code == 200 and "<h1" in home.text and 'class="side"' in home.text
    hop = client.get("/docs", follow_redirects=False)
    assert hop.status_code == 307 and hop.headers["location"] == "/docs/"     # relative, so it survives the HTTPS gateway
    assert client.get("/docs", follow_redirects=True).status_code == 200
    ref = client.get("/api-reference")
    assert ref.status_code == 200 and "swagger" in ref.text.lower()
    assert client.get("/openapi.json").status_code == 200
    for asset in ("/docs/docs.css", "/docs/docs.js"):
        assert client.get(asset).status_code == 200, asset


def test_every_page_is_served_as_html_and_as_markdown(client):
    assert len(PAGES) >= 20
    for slug, title in PAGES:
        page = client.get(f"/docs/{slug}.html")
        assert page.status_code == 200 and f"<title>{title}" in page.text.replace("&#x27;", "'"), slug
        assert page.text.count('aria-current="page"') == 2, slug          # the Docs link in the header and this page in the sidebar
        twin = client.get(f"/docs/{slug}.md")
        assert twin.status_code == 200 and twin.headers["content-type"].startswith("text/plain"), slug
        assert twin.text.startswith(f"# {title}\n"), slug
    assert client.get("/docs/nope.md").status_code == 404
    assert client.get("/docs/nope.html").status_code == 404


def test_llms_index_lists_every_page(client):
    index = client.get("/llms.txt")
    assert index.status_code == 200 and index.headers["content-type"].startswith("text/plain")
    for slug, title in PAGES:
        assert f"[{title}](/docs/{slug}.md)" in index.text, slug
    full = client.get("/llms-full.txt")
    assert full.status_code == 200 and all(f"# {title}\n" in full.text for _, title in PAGES)


def test_links_between_pages_land():
    anchors = {slug: set(re.findall(r'id="([^"]+)"', (DOCS_DIR / f"{slug}.html").read_text())) for slug, _ in PAGES}
    for slug, _ in PAGES:
        text = (DOCS_DIR / f"{slug}.html").read_text()
        for href in re.findall(r'href="([^"]+)"', text):
            if href.startswith(("http://", "https://", "data:")) or href in ("/", "/docs/", "/llms.txt", "/api-reference", "/workspace.html") or href.startswith("docs.css?v="):
                continue
            target, _, frag = href.partition("#")
            name = target.removesuffix(".html").removesuffix(".md") if target else slug
            assert name in anchors, f"{slug}: {href}"
            if frag:
                assert frag in anchors[name], f"{slug}: {href}"


@pytest.mark.skipif(not SITE.is_dir(), reason="the docs sources are not in this checkout")
def test_built_pages_match_their_sources():
    """Edit docs/site/<page>.md, then run scripts/build_docs.py. This fails when the second step was skipped."""
    for slug, _ in PAGES:
        digest = hashlib.sha256((SITE / f"{slug}.md").read_bytes()).hexdigest()
        assert f'<meta name="docs-source" content="{digest}">' in (DOCS_DIR / f"{slug}.html").read_text(), f"{slug}.html is out of date"
    assert {p.stem for p in SITE.glob("*.md")} == {slug for slug, _ in PAGES}
    assert {p.stem for p in DOCS_DIR.glob("*.html")} == {slug for slug, _ in PAGES}


def test_pages_hold_nothing_private_and_follow_the_writing_rules():
    private = [r"ac215-\d+", r"\b\d{12}\b", r"run\.app", r"wandb\.ai", r"iam\.gserviceaccount", r"gs://", r"c-[0-9a-f]{10}", r"sk-[A-Za-z0-9]{8,}"]
    style = [r", not ", r"; not ", r"genuinely", r"actually matter", r"rather than"]
    for slug, _ in PAGES:
        text = (DOCS_DIR / f"{slug}.md").read_text()
        for pattern in private:
            assert not re.search(pattern, text), f"{slug}.md: {pattern}"
        for pattern in style:
            assert not re.search(pattern, text, re.I), f"{slug}.md: {pattern!r}"
