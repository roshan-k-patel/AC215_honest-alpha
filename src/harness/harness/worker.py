"""Single-host queue consumer. Only metadata and run artifacts are mounted here.

A process lock prevents two consumers. On restart, a job claimed by the previous
worker is marked interrupted and preserved, never repeated against a spent ledger.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def write_json(path, value):
    temp = path.with_name(path.name + ".worker.tmp")
    with temp.open("w") as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


def recover(root):
    for path in root.glob("r-*/launch.json"):
        receipt = json.loads(path.read_text())
        if receipt["state"] == "running":
            receipt.update(state="uncertain", process_error="Worker stopped before a completion receipt. Partial tests remain counted; this job was not replayed.")
            write_json(path, receipt)


def execute(folder, timeout=540):
    receipt_path = folder / "launch.json"
    receipt = json.loads(receipt_path.read_text())
    if receipt["state"] != "queued":
        return
    receipt.update(state="running", started=dt.datetime.now(dt.timezone.utc).isoformat())
    write_json(receipt_path, receipt)
    command = [sys.executable, "-m", "harness.run_case", "--case-dir", str(folder / "input"),
               "--out-dir", str(folder), "--run-id", folder.name, "--time-cap-min", "8",
               "--net-of-claims", "--direction-rule", "two_sided"]
    if receipt["demo_mode"]:
        command.append("--stub")
    code = None
    try:
        with (folder / "execution.log").open("w") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = process.wait(timeout=timeout)
            except BaseException:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise
        result = json.loads((folder / "run.json").read_text())
        if code or result.get("status") != "done":
            receipt["process_error"] = "Pipeline did not complete successfully. Inspect the preserved execution.log and stage evidence."
    except Exception as error:
        receipt["process_error"] = f"Pipeline interrupted ({type(error).__name__}); partial tests remain counted."
    receipt.update(state="finished", exit_code=code, ended=dt.datetime.now(dt.timezone.utc).isoformat())
    write_json(receipt_path, receipt)


def main():
    root = Path(os.environ.get("RUNS_DIR", "/runs"))
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        recover(root)
        while True:
            for path in sorted(root.glob("r-*/launch.json")):
                execute(path.parent)
            time.sleep(1)


if __name__ == "__main__":
    main()
