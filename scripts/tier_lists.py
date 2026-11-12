#!/usr/bin/env python3
"""Write, for a built suite, the list of its primary cases (no signal and padding) and the rest.

    python3 scripts/tier_lists.py --suite data/suite/v3_holdout --out data/confirm

The confirmation plan runs the primary cases first and runs two arms a second time on them. A
case's tier is in its answer key only, so the lists are made by this script and written to a
private folder: <out>/<suite name>-primary.txt, -rest.txt and -padding.txt (padding cases alone),
one opaque case id per line. It prints counts and nothing else. The lists order the runs; no agent sees them.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PRIMARY_TIERS = (0, 4)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    primary, rest = [], []
    for key in sorted((a.suite / "answer_keys").glob("*/answer_key.json")):
        k = json.loads(key.read_text())
        opaque = key.parent.name
        (primary if int(k["tier"]) in PRIMARY_TIERS else rest).append(opaque)
    if not primary and not rest:
        raise SystemExit(f"no answer keys under {a.suite}/answer_keys")
    a.out.mkdir(parents=True, exist_ok=True)
    padding = [key.parent.name for key in sorted((a.suite / "answer_keys").glob("*/answer_key.json"))
               if int(json.loads(key.read_text())["tier"]) == 4]
    for name, ids in (("primary", primary), ("rest", rest), ("padding", padding)):
        (a.out / f"{a.suite.name}-{name}.txt").write_text("".join(i + "\n" for i in ids))
    print(f"{a.suite.name}: {len(primary)} primary cases (no signal and padding), {len(rest)} others")
    return 0


if __name__ == "__main__":
    sys.exit(main())
