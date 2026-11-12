#!/usr/bin/env python3
"""Archive the record of every run and copy it somewhere that is not this machine.

    python3 scripts/backup_runs.py            # data/backups/runs-<UTC time>.tar.gz, then the upload

Kept per run folder: run.json, claim.json, outcome.json, transcript.jsonl, launch.log and stages/*.json.
Also kept: the scorecard, the comparison files and their ledger. Left out: workspaces and data files.
The archive holds outcome.json, which says which variable was planted in each suite case, so it goes
only to a private location: RUNS_BACKUP_URL in .env (a gs:// folder), copied with `gcloud storage cp`.
Without that setting the archive is written locally and the script says so. Standard library only.
"""

from __future__ import annotations

import datetime as dt
import glob
import os
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEEP = ("run.json", "claim.json", "outcome.json", "transcript.jsonl", "launch.log")


def setting(name: str) -> str | None:
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip() or None
    return None


def build(out: Path, runs_dir: Path) -> int:
    n = 0
    with tarfile.open(out, "w:gz") as tar:
        for run in sorted(glob.glob(str(runs_dir / "r-*"))) + sorted(glob.glob(str(runs_dir.parent / "dryrun" / "**" / "r-*"), recursive=True)):
            for name in KEEP:
                p = Path(run, name)
                if p.is_file():
                    tar.add(p, arcname=str(p.relative_to(runs_dir.parent)))
                    n += 1
            for p in sorted(Path(run, "stages").glob("*.json")) if Path(run, "stages").is_dir() else []:
                tar.add(p, arcname=str(p.relative_to(runs_dir.parent)))
                n += 1
        for p in [runs_dir / "comparisons.jsonl", runs_dir / "scorecard.json", *sorted((runs_dir / "comparisons").glob("*.json"))]:
            if p.is_file():
                tar.add(p, arcname=str(p.relative_to(runs_dir.parent)))
                n += 1
    return n


def main() -> int:
    runs_dir = ROOT / "data" / "runs"
    dest = ROOT / "data" / "backups"
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / f"runs-{dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.tar.gz"
    n = build(out, runs_dir)
    print(f"archived {n} files to {out} ({out.stat().st_size / 1e6:.1f} MB)")
    url = setting("RUNS_BACKUP_URL")
    if not url:
        print("RUNS_BACKUP_URL is not set in .env: the archive exists only on this machine")
        return 0
    target = url.rstrip("/") + "/" + out.name
    code = subprocess.run(["gcloud", "storage", "cp", str(out), target], capture_output=True, text=True)
    if code.returncode != 0:
        print(f"upload to {target} failed: {code.stderr.strip()[-300:]}")
        return 1
    print(f"copied to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
