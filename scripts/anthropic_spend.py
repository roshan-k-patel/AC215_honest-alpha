#!/usr/bin/env python3
"""Print the Anthropic spend recorded in every run on this machine; exit 1 at or above a ceiling.

    python3 scripts/anthropic_spend.py 165

The figure is the sum of `usage.cost_usd` over every run.json whose model is an Anthropic model,
as the client library priced it. The provider's console holds the billed amount.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def total() -> float:
    spent = 0.0
    paths = glob.glob(str(ROOT / "data" / "runs" / "r-*" / "run.json"))
    paths += glob.glob(str(ROOT / "data" / "dryrun" / "**" / "run.json"), recursive=True)
    for p in paths:
        try:
            d = json.loads(Path(p).read_text())
        except (OSError, ValueError):
            continue
        if str(d.get("model_id", "")).startswith("anthropic/"):
            spent += (d.get("usage") or {}).get("cost_usd") or 0
    return spent


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ceiling = float(argv[0]) if argv else float("inf")
    spent = total()
    print(f"Anthropic spend so far ${spent:.2f}" + (f" (ceiling ${ceiling:.0f})" if argv else ""))
    return 0 if spent < ceiling else 1


if __name__ == "__main__":
    sys.exit(main())
