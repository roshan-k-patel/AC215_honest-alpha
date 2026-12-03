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
            run_path = path.parent / "run.json"
            try:
                record = json.loads(run_path.read_text())
            except (OSError, ValueError):
                record = {"run_id": path.parent.name}
            record.update(status="interrupted", claim_valid=False, error=receipt["process_error"])
            write_json(run_path, record)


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
        child_env = dict(os.environ)
        if not receipt["demo_mode"]:
            if not receipt.get("model_id"):
                raise ValueError("Live job has no pinned model; refuse an ambiguous launch")
            child_env["LLM_MODEL"] = receipt["model_id"]
        with (folder / "execution.log").open("w") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=child_env)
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
    if "process_error" in receipt:
        # Never let an old or partially written claim appear to be a successful run.
        # Evidence is preserved, but the API treats this run as failed.
        path = folder / "run.json"
        try:
            result = json.loads(path.read_text())
        except (OSError, ValueError):
            result = {"run_id": folder.name}
        result.update(status="failed", claim_valid=False, error=receipt["process_error"])
        write_json(path, result)
    write_json(receipt_path, receipt)


def main():
    stopping = False
    def request_stop(signum, frame):
        nonlocal stopping
        # PID 1 must explicitly handle SIGTERM. Finish the claimed job within its
        # timeout, then stop before taking another one. Forced termination still
        # uses the existing fail-closed recovery path on the next startup.
        stopping = True
    signal.signal(signal.SIGTERM, request_stop)
    root = Path(os.environ.get("RUNS_DIR", "/runs"))
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        recover(root)
        while not stopping:
            for path in sorted(root.glob("r-*/launch.json")):
                if stopping:
                    break
                execute(path.parent)
            time.sleep(1)


if __name__ == "__main__":
    main()
