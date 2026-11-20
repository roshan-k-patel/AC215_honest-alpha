#!/usr/bin/env python3
"""Rebuild docs/slides/ms3-likely-questions.pdf from Part B of the speaker script.

    python3 docs/slides/make_questions_pdf.py

Needs pandoc and Google Chrome (used headless to print the page).
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DECK = "https://claude.ai/artifact/2zCM5xZM1JTQcDrwSRDMVp"
CSS = """
@page { size: Letter; margin: 0.85in 0.95in; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.45; color: #16181D; }
h1 { font-family: Helvetica, Arial, sans-serif; font-size: 20pt; line-height: 1.2; margin: 0 0 6pt; }
h3 { font-family: Helvetica, Arial, sans-serif; font-size: 12.5pt; color: #4A3DB0; margin: 18pt 0 9pt; padding-bottom: 3pt; border-bottom: 1.5pt solid #DDD9CE; break-after: avoid; }
p { margin: 0 0 7pt; }
.q { break-inside: avoid; margin: 0 0 12pt; }
.qq { font-family: Helvetica, Arial, sans-serif; font-weight: bold; font-size: 11pt; margin: 0 0 3pt; break-after: avoid; }
.sl { font-weight: normal; font-size: 9pt; color: #6B7080; margin-left: 6pt; white-space: nowrap; }
ul { margin: 0 0 8pt; padding-left: 16pt; } li { margin-bottom: 7pt; break-inside: avoid; }
code { font-family: Menlo, monospace; font-size: 9.5pt; }
"""


def main() -> None:
    s = (HERE / "ms3-speaker-script.md").read_text()
    b = s[s.index("## Part B. Questions Patrick is likely to ask"):s.index("## Part C.")]
    b = b.replace("## Part B. Questions Patrick is likely to ask", "# Honest Alpha, Milestone 3: questions Patrick is likely to ask", 1)
    b = re.sub(r"\nThis part is also a PDF to hand round: .*\n", "\n", b)
    b = b.replace("Each answer is short enough to say in about 30 seconds. The slide to show is in brackets.",
                  "Group 69 · Roshan Patel, Brandon Li, Saul Richardson\n\nEach answer is short enough to say in about 30 seconds. "
                  f"The slide to show is noted beside the question. Slide numbers refer to the deck at {DECK}.")
    b = b.rstrip().rstrip("-").rstrip()
    b = re.sub(r"\n\*\*(\d+)\. (.*?)\*\* ?(\[[^\]]*\])?\n",
               lambda m: f'\n<p class="qq">{m.group(1)}\\. {m.group(2)}' + (f' <span class="sl">{m.group(3)[1:-1]}</span>' if m.group(3) else "") + "</p>\n\n", b)
    with tempfile.TemporaryDirectory() as d:
        md, body, page = Path(d) / "b.md", Path(d) / "body.html", Path(d) / "page.html"
        md.write_text(b)
        subprocess.run(["pandoc", str(md), "-f", "markdown", "-t", "html", "-o", str(body)], check=True)
        out = ""
        parts = re.split(r'(?=<p class="qq">)', body.read_text())
        out += parts[0]
        for seg in parts[1:]:
            m = re.search(r"<h[23]", seg)
            cut = m.start() if m else len(seg)
            out += f'<div class="q">{seg[:cut]}</div>{seg[cut:]}'
        page.write_text(f'<!doctype html><meta charset="utf-8"><title>Honest Alpha MS3: likely questions</title><style>{CSS}</style><body>{out}</body>')
        pdf = HERE / "ms3-likely-questions.pdf"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", f"file://{page}"],
                       check=True, capture_output=True)
        print(f"wrote {pdf} ({out.count(chr(60) + 'div class=')} questions)")


if __name__ == "__main__":
    main()
