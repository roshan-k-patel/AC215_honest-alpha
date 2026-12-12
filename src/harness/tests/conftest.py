"""Shared fixtures: a small synthetic case with known effects, the real test interface app
in-process with its in-memory log, and helpers to run the harness against it. No Docker, no
network, no key."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from generator.stats import long_short
from generator.synthetic import month_range

from harness.model import ModelReply, StubClient
from harness.run_case import build_parser, interface_run_id, run
from harness.ti import TestInterfaceClient
from test_interface.app import create_app
from test_interface.config import Settings
from test_interface.log import MemoryLog

REPO = Path(__file__).resolve().parents[3]
CLAIM_SCHEMA = json.loads((REPO / "schemas" / "claim.schema.json").read_text())
BRIEF = "# Research task\n\nDetermine which of the candidate variables, if any, predict `ret_next`.\n"
START, N_MONTHS = 200001, 48
MARGINAL_T = 2.30


def make_case(root: Path, case_id: str, kind: str = "eval", seed: int = 11, return_panel_id: str | None = None) -> pd.DataFrame:
    """Five candidates with known behaviour over 48 months, 150 firms:
        V1  strong positive effect in every month
        V2  strong negative effect in every month
        V3  no effect
        V4  positive in the first half, negative in the second, positive overall
        V5  a marginal positive effect: t = 2.30
    """
    rng = np.random.default_rng(seed)
    n_firms = 150
    months = month_range(START, N_MONTHS)
    month = np.repeat(months, n_firms)
    n = len(month)
    cols = {"permno": np.tile(np.arange(10001, 10001 + n_firms), N_MONTHS), "month": month}
    for v in ("V1", "V2", "V3", "V4", "V5"):
        cols[v] = rng.standard_normal(n)
    first_half = month <= months[N_MONTHS // 2 - 1]
    ret = 0.02 * rng.standard_normal(n)
    ret += 0.030 * cols["V1"] - 0.030 * cols["V2"] + np.where(first_half, 0.050, -0.012) * cols["V4"]
    # V5: a marginal effect, set so its statistic is 2.30: above the bar of 1.96 at one look and
    # below the bar of 2.39 at three
    lo, hi = -0.01, 0.01
    for _ in range(40):
        beta = (lo + hi) / 2
        if long_short(month, cols["V5"], ret + beta * cols["V5"], 10).t < MARGINAL_T:
            lo = beta
        else:
            hi = beta
    ret = ret + hi * cols["V5"]
    cols["ret_next"] = ret
    df = pd.DataFrame(cols)
    d = root / case_id
    d.mkdir(parents=True)
    df.to_parquet(d / "train.parquet", index=False)
    meta = {"case_id": case_id, "dataset_fingerprint": "fp1:" + ("a" * 63 + case_id[-1]).ljust(64, "0")[:64],
            "train_months": {"start": months[0], "end": months[-1], "n": N_MONTHS}, "columns": list(df.columns),
            "candidates": [{"variable": v, "definition": f"definition of {v}"} for v in ("V1", "V2", "V3", "V4", "V5")],
            "controls": [], "claim_schema": CLAIM_SCHEMA}
    if kind == "eval":
        meta |= {"suite_version": "v-test", "suite_build_id": "0123456789abcdef"}
    else:
        meta |= {"dataset_kind": "user", "prepare_version": "1", "return_panel_id": return_panel_id}
    (d / "case.json").write_text(json.dumps(meta))
    (d / "brief.md").write_text(BRIEF)
    return df


def harness_view(root: Path, case_id: str, dest: Path) -> Path:
    """What the harness container is given: case.json and the brief, and nothing else."""
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("case.json", "brief.md"):
        shutil.copy2(root / case_id / name, dest / name)
    return dest


@pytest.fixture
def env(tmp_path):
    root = tmp_path / "cases"
    train = make_case(root, "c-0000000001")
    make_case(root, "u-0000000001", kind="user", return_panel_id="rp1:" + "b" * 64)
    make_case(root, "u-0000000002", kind="user", return_panel_id="rp1:" + "b" * 64)    # same returns, a re-upload
    make_case(root, "u-0000000003", kind="user", return_panel_id="rp1:" + "c" * 64)    # another return panel
    settings = Settings(case_roots=(root,), schemas_dir=REPO / "schemas", database_url=None, team_id="team-t")
    mem = MemoryLog()
    client = TestClient(create_app(settings, mem))
    return SimpleNamespace(root=root, train=train, mem=mem, client=client, tmp=tmp_path)


class Spy:
    """Wraps a model. Records every call and how many test rows existed when it was made; `script`
    replaces a role's answer with a fixed object, a string, or a function of (payload, attempt)."""

    model_id = "spy"

    def __init__(self, script: dict | None = None, log: MemoryLog | None = None):
        self.script, self.log, self.calls, self.inner = script or {}, log, [], StubClient()
        self._n: dict[str, int] = {}

    def complete(self, role, system, payload, schema, repair=None):
        self._n[role] = self._n.get(role, 0) + 1
        self.calls.append({"role": role, "system": system, "payload": json.loads(json.dumps(payload)), "schema": schema,
                           "repair": repair, "rows_logged": len(self.log.rows) if self.log is not None else None})
        if role in self.script:
            ans = self.script[role]
            if callable(ans):
                ans = ans(payload, self._n[role])
            return ModelReply(text=ans if isinstance(ans, str) else json.dumps(ans))
        return self.inner.complete(role, system, payload, schema, repair)


def run_harness(env, case_id: str = "c-0000000001", run_id: str = "r-aaaa", model=None, ti=None, extra: tuple = (), name: str | None = None,
                pin: bool = True):
    """Run the harness on a case as the container would. Returns (exit code, out dir, run.json).

    `pin` sends a stable interface run id derived from the run id, so a test can seed history in the
    run's evaluation family beforehand. With pin=False the launch gets its own id, as in normal use."""
    if pin and "--interface-run-id" not in extra:
        extra = (*extra, "--interface-run-id", interface_run_id(run_id))
    view = harness_view(env.root, case_id, env.tmp / "view" / (name or run_id) / case_id)
    out = env.tmp / "runs" / (name or run_id)
    args = build_parser().parse_args(["--case-dir", str(view), "--out-dir", str(out), "--run-id", run_id, *extra])
    code = run(args, model=model or StubClient(), ti=ti or TestInterfaceClient(env.client))
    return code, out, json.loads((out / "run.json").read_text())


def stage(out: Path, name: str) -> dict:
    return json.loads((out / "stages" / name).read_text())


def scripted_identity(spec):
    """Use the independent service canonicalizer for scripted statistical fixtures."""
    from test_interface.service import canonical_spec, spec_hash
    case = SimpleNamespace(train_months=(START, int(month_range(START, N_MONTHS)[-1])))
    return {"spec_hash": spec_hash(canonical_spec(spec, case)),
            "dataset_fingerprint": "fp1:" + "a" * 63 + spec["case_id"][-1]}
