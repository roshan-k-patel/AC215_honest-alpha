#!/usr/bin/env python3
"""Upload the settings sweep to Weights & Biases: one W&B run per settings variant.

Each run carries the variant's seven settings as its config and its scored rates as its summary, so
a W&B parallel-coordinates panel can be drawn over them (settings as the axes, a rate as the last
axis and the colour). It reads the file written by scripts/build_sweep_data.py and sends only what
is in it: settings and counts per variant, no case id and no variable name.

    cd src/scorer && uv run --frozen --extra wandb python ../../scripts/log_sweep_wandb.py
    ... --offline        write the runs locally; sync later with `wandb sync`
    ... --dry-run        print what would be sent and send nothing

Run ids are fixed (sweep-<model>-<variant>), so a second upload updates the same runs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "scorer"))
from scorer import tracking  # noqa: E402

DATA = ROOT / "src" / "api" / "api" / "static" / "data" / "sweep.json"
GROUP = "settings-sweep"


def payloads(data: dict) -> list[dict]:
    out = []
    for model_id, m in data["models"].items():
        short = m["name"].lower().replace(" ", "").replace(".", "")
        for a in m["arms"]:
            config = {"model": m["name"], "model_id": model_id, "suite": f"{data['suite']} (practice cases)", "variant": a["arm"],
                      "part_of_the_32_variant_screen": a["in_screen"], "settings_from": a["settings_from"]}
            config |= {k: (v if v is not None else "not recorded") for k, v in a["settings"].items()}
            summary = {k: a[k] for k in ("false_positive_rate", "power", "decoy_false_claim_rate", "false_claim_rate_all_cases", "cost_per_run", "runs")}
            summary |= {f"count/{k}": v for k, v in a["counts"].items()}
            out.append({"id": f"sweep-{short}-{a['arm']}", "name": f"sweep · {m['name']} · {a['arm']}", "config": config, "summary": summary,
                        "tags": ["settings-sweep", "practice-suite", short]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    rows = payloads(json.loads(args.data.read_text()))
    tracking.assert_safe(rows)
    if args.dry_run:
        print(json.dumps(rows[0], indent=1))
        print(f"{len(rows)} runs would be sent to group {GROUP!r}")
        return 0
    settings = tracking.load_settings(offline=args.offline)
    key = tracking.load_api_key()
    wb = tracking._wandb()
    url = None
    for r in rows:
        run = tracking._init(wb, settings, key, id=r["id"], resume="allow", name=r["name"], group=GROUP, job_type="sweep-variant",
                             config=r["config"], tags=r["tags"])
        run.summary.update(r["summary"])
        url = getattr(run, "url", None) or url
        run.finish()
    print(f"sent {len(rows)} runs to group {GROUP!r}" + (f"; last run: {url}" if url else " (offline)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
