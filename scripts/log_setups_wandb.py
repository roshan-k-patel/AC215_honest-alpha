#!/usr/bin/env python3
"""Upload one W&B run per setup, model and set of datasets, so the setups can be charted side by side.

The settings sweep (scripts/log_sweep_wandb.py) holds only the pipeline. This adds the baselines
with the same metric names, and a `setup`, `harness` and `role` on every run:

    setup    1 No rules | 2 Rules in the prompt | 3 Rules in code
    harness  OpenHands | Claude Code | Codex CLI | Our harness
    role     baseline | control | ours

It reads scored run folders and sends counts per kind of dataset only: no case id, no variable name.

    cd src/scorer && uv run --frozen --extra wandb python ../../scripts/log_setups_wandb.py
    ... --dry-run        print what would be sent and send nothing

Run ids are fixed (setup-<datasets>-<model>-<harness>-<rules>), so a second upload updates the same runs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "scorer"))
sys.path.insert(0, str(ROOT / "scripts"))
from build_sweep_data import score  # noqa: E402
from scorer import tracking  # noqa: E402

RUNS = ROOT / "data" / "runs"
GROUP = "setup-comparison"
MODELS = {"opus": ("Opus 5.5", "anthropic/claude-opus-5-5"), "haiku": ("Haiku 5.5", "anthropic/claude-haiku-5-5"),
          "gpt": ("gpt-6.1-sol", "gpt-6.1-sol")}
NEW = ("v3holdout", "v3null", "v3signal")
SETUPS = {  # (setup, harness, role)
    "none-openhands": ("1 No rules", "OpenHands", "baseline"),
    "prompt-openhands": ("2 Rules in the prompt", "OpenHands", "control"),
    "none-claudecode": ("1 No rules", "Claude Code", "baseline"),
    "prompt-claudecode": ("2 Rules in the prompt", "Claude Code", "control"),
    "none-codex": ("1 No rules", "Codex CLI", "baseline"),
    "prompt-codex": ("2 Rules in the prompt", "Codex CLI", "control"),
    "code-ours": ("3 Rules in code", "Our harness", "ours"),
}
# (datasets, model, setup key, run-folder prefixes)
ARMS = [
    ("practice", "opus", "none-openhands", ["r-v3dev-baseline-opus55-"]),
    ("practice", "haiku", "none-openhands", ["r-v3dev-baseline-haiku55-"]),
    ("practice", "gpt", "none-openhands", ["r-v3dev-baseline-gpt61-"]),
    ("practice", "opus", "none-claudecode", ["r-v3dev-claudecode-opus55-"]),
    ("practice", "haiku", "none-claudecode", ["r-v3dev-claudecode-haiku55-"]),
    ("practice", "opus", "prompt-claudecode", ["r-v3dev-claudecode-opus55rules-"]),
    ("practice", "haiku", "prompt-claudecode", ["r-v3dev-claudecode-haiku55rules-"]),
    ("practice", "gpt", "none-codex", ["r-v3dev-codex-gpt61-"]),
    ("practice", "gpt", "prompt-codex", ["r-v3dev-codex-gpt61rules-"]),
    ("practice", "opus", "code-ours", ["r-v3dev-harness-opus55frozen-"]),
    ("practice", "haiku", "code-ours", ["r-v3dev-harness-screen32-"]),      # the screen arm with the frozen settings
    ("practice", "gpt", "code-ours", ["r-v3dev-harness-gpt61frozen-"]),
    ("new", "opus", "none-openhands", [f"r-{s}-baseline-opfree-" for s in NEW]),
    ("new", "opus", "prompt-openhands", [f"r-{s}-baseline-opdisc-" for s in NEW]),
    ("new", "opus", "code-ours", [f"r-{s}-harness-opfrozen-" for s in NEW]),
    ("new", "haiku", "none-openhands", [f"r-{s}-baseline-hkfree-" for s in NEW]),
    ("new", "haiku", "prompt-openhands", [f"r-{s}-baseline-hkdisc-" for s in NEW]),
    ("new", "haiku", "code-ours", [f"r-{s}-harness-hkfrozen-" for s in NEW]),
]
DATASETS = {"practice": "60 practice datasets", "new": "280 new datasets"}


def read(prefixes: list[str]) -> list[tuple[dict, dict, dict | None]]:
    rows = []
    for prefix in prefixes:
        for folder in sorted(RUNS.glob(prefix + "c-*")):
            try:
                run = json.loads((folder / "run.json").read_text())
            except (OSError, ValueError):
                continue
            outcome = None
            if (folder / "outcome.json").is_file():
                outcome = json.loads((folder / "outcome.json").read_text())
            rows.append((run, {}, outcome))
    return rows


def payloads() -> list[dict]:
    out = []
    for datasets, m, key, prefixes in ARMS:
        rows = read(prefixes)
        if not rows:
            raise SystemExit(f"no run folders for {prefixes}")
        s = score(rows)
        setup, harness, role = SETUPS[key]
        name, model_id = MODELS[m]
        priced = sum(1 for run, _, _ in rows if (run.get("usage") or {}).get("cost_usd") is not None)
        summary = {k: s[k] for k in ("false_positive_rate", "power", "decoy_false_claim_rate", "false_claim_rate_all_cases", "runs")}
        if priced == len(rows):           # Codex on a subscription reports tokens and no cost
            summary["cost_per_run"] = s["cost_per_run"]
        summary |= {f"count/{k}": v for k, v in s["counts"].items()}
        config = {"setup": setup, "harness": harness, "role": role, "model": name, "model_id": model_id,
                  "datasets": DATASETS[datasets], "setup_and_harness": f"{setup} · {harness}"}
        out.append({"id": f"setup-{datasets}-{m}-{key}", "name": f"{DATASETS[datasets]} · {name} · {setup} · {harness}",
                    "config": config, "summary": summary, "tags": ["setup-comparison", datasets, m, role]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    rows = payloads()
    tracking.assert_safe(rows)
    if args.dry_run:
        for r in rows:
            c = r["summary"]
            print(f"{r['name']:74s} runs {c['runs']:3d}  copy {c['count/decoy_k']}/{c['count/decoy_n']}  "
                  f"empty {c['count/nothing_k']}/{c['count/nothing_n']}  found {c['count/found_k']}/{c['count/found_n']}  cost {c.get('cost_per_run')}")
        print(f"{len(rows)} runs would be sent to group {GROUP!r}")
        return 0
    settings = tracking.load_settings(offline=args.offline)
    key = tracking.load_api_key()
    wb = tracking._wandb()
    url = None
    for r in rows:
        run = tracking._init(wb, settings, key, id=r["id"], resume="allow", name=r["name"], group=GROUP, job_type="setup-summary",
                             config=r["config"], tags=r["tags"])
        run.summary.update(r["summary"])
        url = getattr(run, "url", None) or url
        run.finish()
    print(f"sent {len(rows)} runs to group {GROUP!r}" + (f"; last run: {url}" if url else " (offline)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
