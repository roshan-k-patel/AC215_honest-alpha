#!/usr/bin/env python3
"""Build the public docs site from docs/site/*.md into src/api/api/static/docs/.

    uv run --no-project --with markdown==3.7 python scripts/build_docs.py

Each page becomes <slug>.html, plus a Markdown copy at <slug>.md for agents. llms.txt indexes the Markdown
copies and llms-full.txt joins them. The API serves the folder at /docs. The output is committed, so the
image needs no build step; src/api/tests/test_docs_site.py fails when a page is out of date.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/site"
OUT = ROOT / "src/api/api/static/docs"
SUMMARY = "Honest Alpha runs a search for return-predicting signals on a server that counts every statistical test in an append-only ledger, raises the t-statistic a result must reach as the count grows, and allows one check on held-back data."
LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect x=".5" y=".5" width="31" height="31" rx="6.5" fill="#15141f" stroke="#3d3e4c"/>'
        '<rect x="4" y="12.6" width="24" height="1.6" fill="#d3ae66"/><path d="M4.5 22 L8.5 20 L11.5 23 L16 6.5 L20.5 22.5 L24 19.5 L27.5 22" '
        'fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='.5' y='.5' width='31' height='31' rx='6.5' "
        "fill='%2315141f' stroke='%233d3e4c'/%3E%3Crect x='4' y='12.6' width='24' height='1.6' fill='%23d3ae66'/%3E%3Cpath d='M4.5 22 L8.5 20 L11.5 23 "
        "L16 6.5 L20.5 22.5 L24 19.5 L27.5 22' fill='none' stroke='%23fff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")
GITHUB = "https://github.com/roshan-k-patel/AC215_honest-alpha"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Honest Alpha docs</title>
<meta name="description" content="{description}">
<meta name="docs-source" content="{digest}">
<link rel="icon" type="image/svg+xml" href="{icon}">
<link rel="alternate" type="text/markdown" href="{slug}.md">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,500;12..96,600;12..96,800&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="docs.css?v={assets}">
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="nav">
  <div class="bar">
    <a class="brand" href="/" aria-label="Honest Alpha home">{logo}Honest Alpha</a>
    <nav class="nav-links" aria-label="Main">
      <a href="/docs/" aria-current="page">Docs</a>
      <a href="{github}">GitHub</a>
      <a href="/workspace.html">Log in</a>
    </nav>
  </div>
</header>
<div class="shell">
  <details class="menu"><summary>Docs menu</summary></details>
  <nav class="side" aria-label="Docs">
{sidebar}
  </nav>
  <main id="content">
    <div class="tools"><span class="crumb">{group}</span><span class="grow"></span><button type="button" id="copy-md">Copy page as Markdown</button><a href="{slug}.md">View as Markdown</a></div>
    <article class="{article}">
{body}
    </article>
    <nav class="pager" aria-label="Previous and next">{pager}</nav>
  </main>
  <aside class="toc" aria-label="On this page">{toc}</aside>
</div>
<footer class="foot">
  <div class="bar"><span>© 2026 Honest Alpha</span><span class="grow"></span><a href="/docs/">Docs</a><a href="agents-interface.html">For agents</a><a href="/llms.txt">llms.txt</a><a href="/api-reference">API reference</a><a href="{github}">GitHub</a></div>
</footer>
<script src="docs.js?v={assets}" defer></script>
</body>
</html>
"""


def fail(message: str) -> None:
    sys.exit(f"build_docs: {message}")


def home_layout(body: str) -> str:
    """The docs home keeps its words and gets a layout: two buttons under the intro, the guarantees as one numbered
    card, and each list of pages as a row of cards. The closing "Next" list repeats the cards, so it is left out."""
    intro = re.match(r'<h1 id="overview">Overview</h1>\n<p>.*?</p>\n', body, re.S)
    guarantees = '<h2 id="what-the-server-guarantees">What the server guarantees</h2>\n<ul>'
    closing = re.search(r'<h2 id="next">Next</h2>\n<ul>.*?</ul>\s*$', body, re.S)
    if not intro or body.count(guarantees) != 1 or not closing:
        fail("index.md no longer has the intro, the guarantees list or the Next list that the home layout expects")
    body = body[:closing.start()].rstrip("\n")
    body = body.replace(guarantees, guarantees[:-4] + '<ul class="guar">')
    start = '<p class="start"><a class="go primary" href="quickstart.html">Quickstart</a><a class="go" href="how-it-works.html">How it works</a></p>\n'
    body = body[:intro.end()] + start + body[intro.end():]
    item = re.compile(r'<li><a href="([^"]+)">([^<]+)</a>: (.+?)</li>')

    def cards(m: re.Match) -> str:
        rows = m.group(1).strip().split("\n")
        if not all(item.fullmatch(r) for r in rows):
            return m.group(0)
        out = [f'<li><a href="{href}"><b>{title}</b><span>{text[0].upper() + text[1:]}</span></a></li>' for href, title, text in (item.fullmatch(r).groups() for r in rows)]
        return '<ul class="cards">\n' + "\n".join(out) + "\n</ul>"

    return re.sub(r"<ul>\n(.*?)</ul>", cards, body, flags=re.S)


def main() -> None:
    nav = json.loads((SRC / "nav.json").read_text())
    pages = [(g["group"], slug, title) for g in nav for slug, title in g["pages"]]
    slugs = [slug for _, slug, _ in pages]
    sources = {p.stem for p in SRC.glob("*.md")}
    if missing := [s for s in slugs if s not in sources]:
        fail(f"no source for {missing}")
    if extra := sorted(sources - set(slugs)):
        fail(f"pages not in nav.json: {extra}")
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("*.html")) + list(OUT.glob("*.md")):
        old.unlink()

    # a new address for the stylesheet and script whenever they change, so a browser never shows an old copy
    assets = hashlib.sha256((OUT / "docs.css").read_bytes() + (OUT / "docs.js").read_bytes()).hexdigest()[:10]
    anchors: dict[str, set[str]] = {}
    built: dict[str, str] = {}
    full: list[str] = []
    for i, (group, slug, title) in enumerate(pages):
        text = (SRC / f"{slug}.md").read_text()
        if not text.startswith(f"# {title}\n"):
            fail(f"{slug}.md must start with '# {title}'")
        md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"], extension_configs={"toc": {"toc_depth": "2-3"}})
        body = md.convert(text)
        body = body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
        anchors[slug] = set(re.findall(r'id="([^"]+)"', body))
        heads = [(t["id"], t["name"]) for t in md.toc_tokens if t["level"] == 2]
        if slug == "index":
            body = home_layout(body)
            heads = [h for h in heads if h[0] != "next"]
        toc = ('<div class="label">On this page</div><ul>' + "".join(f'<li><a href="#{a}">{html.escape(n)}</a></li>' for a, n in heads) + "</ul>") if heads else ""
        sidebar = []
        for g in nav:
            sidebar.append(f'    <div class="group"><div class="label">{html.escape(g["group"])}</div><ul>')
            for s, t in g["pages"]:
                href = "/docs/" if s == "index" else f"{s}.html"
                current = ' aria-current="page"' if s == slug else ""
                sidebar.append(f'      <li><a href="{href}"{current}>{html.escape(t)}</a></li>')
            sidebar.append("    </ul></div>")
        link = lambda j: ("/docs/" if slugs[j] == "index" else f"{slugs[j]}.html", pages[j][2])
        pager = ""
        if i > 0:
            href, name = link(i - 1); pager += f'<a class="prev" href="{href}"><span>Previous</span>{html.escape(name)}</a>'
        else:
            pager += "<span></span>"
        if i + 1 < len(pages):
            href, name = link(i + 1); pager += f'<a class="next" href="{href}"><span>Next</span>{html.escape(name)}</a>'
        first = re.search(r"<p>(.*?)</p>", body, re.S)
        description = re.sub(r"<[^>]+>", "", first.group(1)).strip() if first else SUMMARY
        built[slug] = PAGE.format(title=html.escape(title), description=html.escape(description, quote=True), digest=hashlib.sha256(text.encode()).hexdigest(),
                                  icon=ICON, slug=slug, assets=assets, logo=LOGO, github=GITHUB, sidebar="\n".join(sidebar), group=html.escape(group), article="prose home" if slug == "index" else "prose", body=body, pager=pager, toc=toc)
        # the Markdown copy links to the other Markdown copies
        twin = re.sub(r"\]\(([a-z0-9-]+)\.html(#[^)]*)?\)", lambda m: f"]({m.group(1)}.md{m.group(2) or ''})", text)
        (OUT / f"{slug}.md").write_text(twin)
        full.append(twin.strip())

    # every link between pages must land on a page, and on a heading when it names one
    for slug, page in built.items():
        for href in re.findall(r'<article class="prose[^"]*">(.*?)</article>', page, re.S)[0].split('href="')[1:]:
            href = href.split('"', 1)[0]
            if href.startswith(("http://", "https://", "mailto:", "/")):
                continue
            target, _, frag = href.partition("#")
            page_slug = slug if not target else target.removesuffix(".html")
            if target and (not target.endswith(".html") or page_slug not in anchors):
                fail(f"{slug}.md links to a page that does not exist: {href}")
            if frag and frag not in anchors[page_slug]:
                fail(f"{slug}.md links to a heading that does not exist: {href}")
        (OUT / f"{slug}.html").write_text(page)

    lines = ["# Honest Alpha", "", f"> {SUMMARY}", "", "Every page below is plain Markdown. The same pages are at /docs/ as HTML.", ""]
    for g in nav:
        lines.append(f"## {g['group']}")
        lines.append("")
        for s, t in g["pages"]:
            first = re.search(r"^# .*\n+(.+)", (SRC / f"{s}.md").read_text(), re.M)
            note = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", first.group(1)).replace("`", "").split(". ")[0].rstrip(".") if first else ""
            lines.append(f"- [{t}](/docs/{s}.md): {note}.")
        lines.append("")
    lines += ["## Optional", "", "- [All pages in one file](/llms-full.txt)", "- [Generated API reference](/api-reference)", ""]
    (OUT / "llms.txt").write_text("\n".join(lines))
    (OUT / "llms-full.txt").write_text("\n\n---\n\n".join(full) + "\n")
    print(f"built {len(pages)} pages into {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
