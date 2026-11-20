"""Cloud Run entry for the harness: one task runs one case.

The container mounts three things: /briefs (case.json and brief.md per case, read-only, no data
rows), /out (where finished run folders go) and /signal (a flag the other containers watch). It
never mounts the case data. Every statistic comes from the test interface on localhost.

The run is written to local disk and copied to the bucket at the end, so a half-written run never
appears there. The flag is raised whatever happens, so the test interface and the log stop too.
The task ends when this container exits, so it then waits for the log to be written to the bucket.
"""

import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

SIGNAL = Path(os.environ.get("SIGNAL_DIR", "/signal"))
BRIEFS = Path(os.environ.get("BRIEFS_DIR", "/briefs"))
OUT = Path(os.environ.get("OUT_DIR", "/out"))
TI_URL = os.environ.get("TEST_INTERFACE_URL", "http://localhost:8001")


def pick_case() -> str:
    if os.environ.get("CASE_ID"):
        return os.environ["CASE_ID"]
    cases = [c for c in os.environ.get("CASES", "").split(",") if c]
    if not cases:
        raise SystemExit("set CASE_ID, or CASES with one case id per task")
    return cases[int(os.environ.get("CLOUD_RUN_TASK_INDEX", "0")) % len(cases)]


def wait_for_interface(seconds: int = 180) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            urllib.request.urlopen(TI_URL + "/health", timeout=5).read()
            return
        except Exception:  # noqa: BLE001
            time.sleep(2)
    raise SystemExit("the test interface did not answer")


def main() -> int:
    code = 1
    try:
        case_id = pick_case()
        execution = os.environ.get("CLOUD_RUN_EXECUTION", "local")
        run_id = f"r-cloud-{execution}-{case_id}"
        case_dir, run_dir = Path("/tmp/case"), Path("/tmp/run")
        case_dir.mkdir(parents=True, exist_ok=True)
        for name in ("case.json", "brief.md"):
            shutil.copy2(BRIEFS / case_id / name, case_dir / name)
        wait_for_interface()
        cmd = ["python", "-m", "harness.run_case", "--case-dir", str(case_dir), "--out-dir", str(run_dir),
               "--run-id", run_id, "--ti-url", TI_URL]
        if os.environ.get("HARNESS_STUB") == "1":
            cmd.append("--stub")
        code = subprocess.call(cmd)
        dest = OUT / run_id
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(run_dir, dest)
        print(f"run folder copied to {dest}; harness exit code {code}", flush=True)
    finally:
        SIGNAL.mkdir(parents=True, exist_ok=True)
        (SIGNAL / "done").write_text(str(code))
        # The task ends when this container exits, so wait for the log container to write the test
        # log to the bucket. It raises its own flag when the export is finished.
        deadline = time.time() + 120
        while not (SIGNAL / "exported").exists() and time.time() < deadline:
            time.sleep(1)
        print("log export " + ("finished" if (SIGNAL / "exported").exists() else "not confirmed within 120 s"), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
