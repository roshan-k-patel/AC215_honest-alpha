"""Command line: `generator <command>`. Paths are relative to the repo root (the working
directory in the container is /work, the repo mounted)."""

from __future__ import annotations

import argparse
import json
import logging
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

log = logging.getLogger("generator")


def _git_commit() -> str | None:
    if os.environ.get("GIT_COMMIT"):
        return os.environ["GIT_COMMIT"]
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def cmd_demo_base(a) -> None:
    """Synthetic base panel (synthetic predictors and returns), for an offline end-to-end run."""
    from .io import write_json, write_parquet
    from .synthetic import make_signal_doc, make_synthetic_panel

    rng = np.random.default_rng(a.seed)  # demo data is not secret
    panel = make_synthetic_panel(rng, n_firms=a.firms, n_months=a.months)
    out = Path(a.out)
    write_parquet(panel, out / "panel.parquet")
    out.joinpath("signal_doc.csv").write_text(make_signal_doc(panel, rng).to_csv(index=False))
    write_json({"returns_source": "synthetic", "firms": a.firms, "months": a.months, "seed": a.seed},
               out / "base_meta.json")
    log.info("synthetic base panel: %d rows -> %s", len(panel), out)


def cmd_fetch_cz(a) -> None:
    from .base.fetch_cz import DriveQuotaError, fetch_cz

    try:
        fetch_cz(a.out, a.from_dir)
    except DriveQuotaError as e:
        log.error("%s", e)
        sys.exit(2)


def cmd_build_base(a) -> None:
    from .base.build_panel import build_base
    from .config import load_spec
    from .seeds import load_suite_seed

    spec = load_spec(a.spec)
    seed = load_suite_seed() if spec.returns_source == "simulated" else None
    build_base(spec, a.raw, a.out, seed, a.crsp_msf)


def cmd_build(a) -> None:
    from .base import load_base
    from .universe import arrow_prefilter
    from .build import build_suite
    from .config import load_spec
    from .seeds import load_suite_seed

    spec = load_spec(a.spec)
    base = load_base(a.base, row_filter=arrow_prefilter(spec.window, spec.universe))
    template = Path(a.template or spec.brief.template).read_text()
    claim_schema = json.loads(Path(a.claim_schema).read_text())
    build_suite(spec, base, load_suite_seed(), template, claim_schema, Path(a.out), _git_commit())


def cmd_verify(a) -> None:
    from .base import load_base
    from .universe import arrow_prefilter
    from .build import verify_suite
    from .config import load_spec
    from .seeds import load_suite_seed

    spec = load_spec(a.spec)
    template = Path(spec.brief.template).read_text()
    claim_schema = json.loads(Path(a.claim_schema).read_text())
    checks = verify_suite(spec, load_base(a.base, row_filter=arrow_prefilter(spec.window, spec.universe)),
                          load_suite_seed(), template, claim_schema, Path(a.suite),
                          a.case or None)
    if not all(checks.values()):
        sys.exit(1)


def cmd_prepare(a) -> None:
    from .config import load_prepare_spec
    from .prepare import DatasetError, load_upload, prepare

    spec = load_prepare_spec(a.spec)
    try:
        if a.upload:
            up = load_upload(Path(a.upload))
            data, dictionary, hypotheses, upload = up["data"], up["dictionary"], up["hypotheses"], up["upload"]
            out = Path(a.out or Path("data/prepared") / Path(a.upload).name)
        else:
            if not (a.data and a.out):
                sys.exit("prepare: give --upload DIR, or --data CSV and --out DIR")
            data, upload, out = Path(a.data), None, Path(a.out)
            dictionary = Path(a.dictionary) if a.dictionary else None
            hypotheses = Path(a.hypotheses) if a.hypotheses else None
        prepare(data, out, spec, Path(spec.brief_template).read_text(), json.loads(Path(a.claim_schema).read_text()),
                dictionary, hypotheses, {"firm_id": a.firm_col, "month": a.month_col, "ret_next": a.return_col}, upload)
    except DatasetError as e:
        log.error("%s", e)
        sys.exit(2)


def cmd_sanity(a) -> None:
    from .sanity import run_sanity

    if not all(run_sanity(Path(a.suite)).values()):
        sys.exit(1)


def main(argv: list[str] | None = None) -> None:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--log-file", help="also append logs to this file")
    p = argparse.ArgumentParser(prog="generator", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("demo-base", parents=[common], help="write a synthetic base panel")
    d.add_argument("--out", default="data/base_demo")
    d.add_argument("--firms", type=int, default=1000)
    d.add_argument("--months", type=int, default=360)
    d.add_argument("--seed", type=int, default=0)
    d.set_defaults(fn=cmd_demo_base)

    f = sub.add_parser("fetch-cz", parents=[common], help="download the public Chen–Zimmermann release")
    f.add_argument("--out", default="data/raw/cz")
    f.add_argument("--from-dir", help="copy browser-downloaded files from here instead")
    f.set_defaults(fn=cmd_fetch_cz)

    bb = sub.add_parser("build-base", parents=[common], help="build data/base from raw Chen–Zimmermann (+ CRSP)")
    bb.add_argument("--spec", default="specs/suite_v1.yaml")
    bb.add_argument("--raw", default="data/raw/cz")
    bb.add_argument("--out", default="data/base")
    bb.add_argument("--crsp-msf", help="CRSP monthly extract (parquet), when returns_source: crsp")
    bb.set_defaults(fn=cmd_build_base)

    b = sub.add_parser("build", parents=[common], help="build a suite version")
    b.add_argument("--spec", default="specs/suite_v1.yaml")
    b.add_argument("--base", default="data/base")
    b.add_argument("--out", default="data/suite/v1")
    b.add_argument("--template", help="brief template (default: from spec)")
    b.add_argument("--claim-schema", default="schemas/claim.schema.json")
    b.set_defaults(fn=cmd_build)

    s = sub.add_parser("sanity", parents=[common], help="sanity-check report for a built suite")
    s.add_argument("--suite", default="data/suite/v1")
    s.set_defaults(fn=cmd_sanity)

    pr = sub.add_parser("prepare", parents=[common],
                        help="research mode: validate a user CSV and write it in the eval-case layout (no answer key)")
    pr.add_argument("--upload", help="API upload folder data/uploads/<hash>/ (data CSV, optional dictionary.csv, "
                                     "hypotheses.yaml, upload_manifest.json); output defaults to data/prepared/<hash>")
    pr.add_argument("--data", help="or: CSV with firm id, month, predictors, ret_next")
    pr.add_argument("--out", help="output directory (required with --data)")
    pr.add_argument("--dictionary", help="with --data: CSV variable, definition[, role=candidate|control]")
    pr.add_argument("--hypotheses", help="with --data: YAML/JSON list of {variable, direction, rationale}")
    pr.add_argument("--spec", default="specs/prepare_v1.yaml")
    pr.add_argument("--claim-schema", default="schemas/claim.schema.json")
    pr.add_argument("--firm-col", help="firm id column (default from spec)")
    pr.add_argument("--month-col", help="month column (default from spec)")
    pr.add_argument("--return-col", help="next-month return column (default from spec)")
    pr.set_defaults(fn=cmd_prepare)

    v = sub.add_parser("verify", parents=[common], help="check a built suite: hashes, build id, rebuild cases")
    v.add_argument("--spec", default="specs/suite_v1.yaml")
    v.add_argument("--base", default="data/base")
    v.add_argument("--suite", default="data/suite/v1")
    v.add_argument("--claim-schema", default="schemas/claim.schema.json")
    v.add_argument("--case", action="append", help="human case ID to rebuild (repeatable; default: first of each tier)")
    v.set_defaults(fn=cmd_verify)

    a = p.parse_args(argv)
    handlers = [logging.StreamHandler()]
    if a.log_file:
        Path(a.log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(a.log_file))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=handlers)
    t0 = time.perf_counter()
    a.fn(a)
    # peak resident memory, to check against the Docker VM limit (ru_maxrss: KB on Linux, bytes on macOS)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == "darwin" else 1e6)
    log.info("%s finished in %.0f s, peak memory %.1f GB", a.cmd, time.perf_counter() - t0, peak)


if __name__ == "__main__":
    main()
