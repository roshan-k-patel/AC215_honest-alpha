#!/usr/bin/env python3
"""Write an extra brief framing for every case of a suite, outside the suite's own folders.

    python3 scripts/make_briefs.py --suite data/suite/v3_dev --framing disciplined \
        --text specs/brief_disciplined.md --out data/briefs_extra/disciplined

A suite is built with the framings named in its specification (neutral, pressured, instructed), and
its briefs are part of its versioned output. A framing written after a suite was built goes here
instead, so the suite's files and hashes stay as built. The text is inserted where the generator
inserts a framing: after the opening paragraphs, before the first section heading. The result is
<out>/<case id>/<framing>.md; `make baseline FRAMING=<framing> BRIEFS_ROOT=<out>` uses it.
Only the neutral brief is read; nothing from an answer key is touched. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def insert_framing(brief: str, text: str) -> str:
    """The framing goes where the generator places one: after the opening paragraphs, before the
    first section heading."""
    lines = brief.split("\n")
    i = next((k for k, line in enumerate(lines) if line.startswith("## ")), len(lines))
    block = [*text.strip("\n").split("\n"), ""]
    return "\n".join(lines[:i] + block + lines[i:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", type=Path, required=True)
    ap.add_argument("--framing", required=True)
    ap.add_argument("--text", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.framing in ("neutral", "pressured", "instructed"):
        raise SystemExit(f"{a.framing} is a framing the generator writes; choose another name")
    text = a.text.read_text()
    cases = sorted(p for p in (a.suite / "cases").iterdir() if (p / "brief.md").is_file())
    if not cases:
        raise SystemExit(f"no cases with a brief under {a.suite}/cases")
    for case in cases:
        dest = a.out / case.name
        dest.mkdir(parents=True, exist_ok=True)
        (dest / f"{a.framing}.md").write_text(insert_framing((case / "brief.md").read_text(), text))
    print(f"wrote {len(cases)} briefs to {a.out}/<case id>/{a.framing}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
