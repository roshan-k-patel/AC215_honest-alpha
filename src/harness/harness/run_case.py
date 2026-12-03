"""Run the controlled pipeline on one case.

    python -m harness.run_case --case-dir <dir with case.json and brief.md> --out-dir data/runs/<run_id>

The process reads two files, case.json and the brief, and talks to two services: the model
endpoint and the test interface. It never opens train.parquet, the holdout or an answer key;
the container does not mount them. It writes the same run folder as the free agent
(run.json, claim.json, transcript.jsonl) plus stages/, the JSON passed between the steps, so
the scorer and `scorer compare` read both arms the same way.

A run that cannot finish stops closed: status "failed" or "timeout", no claim.json, and the
scorer counts it as "no valid claim".
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

import jsonschema

from . import HARNESS_VERSION
from .config import HarnessParams, load_prompts, load_schemas, prompt_version, prompts_sha, schema_version
from .model import LiteLLMClient, ModelClient, StubClient, provider_credentials
from .pipeline import Pipeline, Recorder, RoleOutputError, StageOrderError, TimeUp
from .ti import InterfaceError, TestInterfaceClient

RUN_ID = re.compile(r"^r-[0-9a-f]+$")     # the test interface's rule for run ids (schemas/spec.schema.json)


def interface_run_id(run_id: str, attempt: str | None = None) -> str:
    """The run id sent to the test interface; run.json records it beside the run id.

    With `attempt` (a value unique to one launch) the id is new for every launch, so a run folder that
    is launched again starts its own family: the looks of the earlier attempt stay in the log under
    their own id and cannot exhaust this attempt's look cap. Without it, a run id that already fits
    the interface's rule is used as is and any other gets a stable hex id derived from it."""
    if attempt is not None:
        return "r-" + hashlib.sha256(f"{run_id}|{attempt}".encode()).hexdigest()[:12]
    return run_id if RUN_ID.match(run_id) else "r-" + hashlib.sha256(run_id.encode()).hexdigest()[:12]


def clear_run_folder(out: Path, run_id: str) -> None:
    """A launch into a folder that holds an earlier attempt starts clean: no claim, outcome, stage
    file or transcript survives, and run.json says `running` until this attempt writes its result.
    A launch that dies early then leaves a folder nobody can read as a finished run."""
    for name in ("claim.json", "outcome.json", "transcript.jsonl"):
        (out / name).unlink(missing_ok=True)
    stages = out / "stages"
    if stages.is_dir():
        for f in stages.glob("*.json"):
            f.unlink()
    (out / "run.json").write_text(json.dumps({"run_id": run_id, "harness_level": "d", "status": "running",
                                              "started": dt.datetime.now(dt.timezone.utc).isoformat()}, indent=1))


def agent_version() -> str:
    try:
        from importlib.metadata import version
        return f"harness {HARNESS_VERSION}; litellm {version('litellm')}"
    except Exception:  # noqa: BLE001
        return f"harness {HARNESS_VERSION}"


def key_fields(case: dict, prompts: dict, schemas: dict, params: HarnessParams) -> dict:
    """Comparability-key fields (schemas/comparability_key.schema.json). A change to any role
    prompt, any role schema or any parameter changes prompt_version or schema_version."""
    return {"code_commit": os.environ.get("GIT_COMMIT") or None,
            "prompt_version": prompt_version(prompts, params),
            "schema_version": schema_version(schemas, case.get("claim_schema")),
            "agent_version": agent_version()}


def validate_claim(claim_path: Path, case: dict, fallback_schema: dict):
    """(claim or None, valid, error), as the free agent's runner reports it."""
    if not claim_path.exists():
        return None, False, "no claim.json written"
    try:
        claim = json.loads(claim_path.read_text())
    except json.JSONDecodeError as e:
        return None, False, f"JSONDecodeError: {str(e)[:300]}"
    try:
        jsonschema.validate(claim, case.get("claim_schema") or fallback_schema)
    except jsonschema.ValidationError as e:
        return claim, False, f"ValidationError: {str(e)[:300]}"
    return claim, True, None


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case-dir", required=True, type=Path, help="directory holding case.json and brief.md (nothing else is read)")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--framing", default="neutral", help="recorded in run.json; the caller picks the brief")
    ap.add_argument("--brief", type=Path, default=None, help="brief file to use in place of the case's brief.md (a framing variant)")
    ap.add_argument("--ti-url", default=os.environ.get("TEST_INTERFACE_URL") or "http://test_interface:8001")
    ap.add_argument("--ti-transport", choices=("rest", "mcp"), default=os.environ.get("TEST_INTERFACE_TRANSPORT", "rest"))
    ap.add_argument("--time-cap-min", type=float, default=float(os.environ.get("HARNESS_TIME_CAP_MIN") or 20.0))
    ap.add_argument("--stub", action="store_true", help="no model: deterministic answers per role (SMOKE mode); the test interface is real")
    # the baseline parameters; each also has an environment variable (HARNESS_MAX_HYPOTHESES, ...)
    ap.add_argument("--max-hypotheses", type=int, default=None)
    ap.add_argument("--max-tests", type=int, default=None)
    ap.add_argument("--max-robustness", type=int, default=None)
    ap.add_argument("--audit-view", choices=("full", "count"), default=None)
    ap.add_argument("--net-of-claims", action="store_true", default=None,
                    help="run the conditional stage: test each surviving claim net of the other surviving claims")
    ap.add_argument("--direction-rule", choices=("pre_registered", "two_sided"), default=None,
                    help="pre_registered: a result counts only in the hypothesis's direction; two_sided: in either, "
                         "and the claim takes the sign the data shows")
    ap.add_argument("--no-hypothesis-reason", dest="hypothesis_reason", action="store_false", default=None,
                    help="the hypothesis JSON has no `reason` field: a change to the structure of what is passed between the steps")
    ap.add_argument("--prompts-dir", type=Path, default=None, help="role prompts to use in place of the built-in ones (a prompt variant)")
    ap.add_argument("--interface-run-id", default=None,
                    help="continue an existing evaluation family on purpose: the run id to send to the test interface "
                         "(r-<hex>). By default every launch gets its own.")
    return ap


def run(args, model: ModelClient | None = None, ti: TestInterfaceClient | None = None) -> int:
    """`model` and `ti` are injected by the tests; the CLI builds them from the environment."""
    out: Path = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    run_id = args.run_id or "r-" + hashlib.sha256(f"{args.case_dir}{time.time()}".encode()).hexdigest()[:10]
    clear_run_folder(out, run_id)
    case = json.loads((args.case_dir / "case.json").read_text())
    brief = (args.brief or args.case_dir / "brief.md").read_text()
    params = HarnessParams.from_env(max_hypotheses=args.max_hypotheses, max_tests=args.max_tests,
                                    max_robustness=args.max_robustness, audit_view=args.audit_view,
                                    net_of_claims=args.net_of_claims, direction_rule=args.direction_rule,
                                    hypothesis_reason=args.hypothesis_reason)
    prompts = load_prompts(args.prompts_dir, params)
    schemas = load_schemas(hypothesis_reason=params.hypothesis_reason)
    if args.interface_run_id and not RUN_ID.match(args.interface_run_id):
        raise SystemExit("--interface-run-id must look like r-<hex>")
    ti_run_id = args.interface_run_id or interface_run_id(run_id, uuid.uuid4().hex)

    effort = base_url = None
    if model is None:
        if args.stub:
            model = StubClient()
        else:
            name = os.environ["LLM_MODEL"]
            api_key, base_url = provider_credentials(name)
            effort = os.environ.get("LLM_REASONING_EFFORT") or None
            if os.environ.get("HARNESS_DROP_REASONING_EFFORT"):
                effort = None          # for a model whose provider refuses the parameter; run.json then records null
            model = LiteLLMClient(name, api_key, base_url, effort, params.max_output_tokens)
    own_ti = ti is None
    if own_ti:
        if args.ti_transport == "mcp":
            from .mcp_ti import MCPTestInterfaceClient
            ti = MCPTestInterfaceClient(args.ti_url.rstrip("/") + "/mcp", ti_run_id, case["case_id"],
                                        os.environ.get("TI_MCP_TOKEN"))
        else:
            ti = TestInterfaceClient.from_url(args.ti_url)

    stages = out / "stages"
    stages.mkdir(exist_ok=True)
    (stages / "00_prompts.json").write_text(json.dumps(
        {role: {"sha": hashlib.sha256(text.encode()).hexdigest(), "text": text} for role, text in prompts.items()}, indent=1))
    (stages / "00_params.json").write_text(json.dumps(
        {"harness_params": params.as_dict(), "params_sha": params.sha(), "prompts_sha": prompts_sha(prompts),
         **key_fields(case, prompts, schemas, params)}, indent=1))

    recorder = Recorder(out / "transcript.jsonl")
    started = time.time()
    pipe = Pipeline(case, brief, params, model, ti, prompts, schemas, out, ti_run_id, recorder,
                    deadline=started + args.time_cap_min * 60)
    status, error = "done", None
    interface = None
    try:
        if own_ti:
            ti.wait_ready()           # the service may still be starting; an injected client (tests) is ready
        # A case the interface does not serve would have every test refused and end as an empty
        # claim, which reads as "no predictor found". Stop before any model call instead.
        read_settings = getattr(ti, "settings", None)      # absent only on the tests' scripted stand-ins
        if read_settings is not None:
            interface = read_settings()
            pipe.interface_settings = interface
            if params.direction_rule == "two_sided" and interface.get("two_sided") is not True:
                raise InterfaceError("Two-sided direction selection requires a two-sided statistical-service hurdle")
        has_case = getattr(ti, "has_case", None)
        if has_case is not None and not has_case(case["case_id"]):
            raise InterfaceError(f"case {case['case_id']} is not served by the test interface "
                                 "(is SUITE_VERSION in .env the suite this case belongs to?)")
        pipe.run()
    except TimeUp as e:
        status, error = "timeout", str(e)
    except (RoleOutputError, InterfaceError, StageOrderError, jsonschema.ValidationError) as e:
        status, error = "failed", f"{type(e).__name__}: {str(e)[:500]}"
    except Exception as e:  # noqa: BLE001  a model or network error: stop closed, keep the record
        status, error = "failed", f"{type(e).__name__}: {str(e)[:500]}"
    elapsed = time.time() - started
    if status != "done":
        (out / "claim.json").unlink(missing_ok=True)  # stop closed: an unfinished run has no claim
        recorder.event("HarnessDecisionEvent", {"stage": "stopped", "status": status, "error": error, "stages_done": pipe.done})

    claim, claim_valid, claim_error = validate_claim(out / "claim.json", case, schemas["claim"])
    summary = {
        "run_id": run_id, "case_id": case["case_id"], "harness_level": "d", "brief_framing": args.framing,
        "model_id": model.model_id, "reasoning_effort": effort, "base_url": base_url,
        "status": status, "error": error, "wall_seconds": round(elapsed, 1),
        "caps": {"time_cap_min": args.time_cap_min},
        "counts": {"events": recorder.n, "model_calls": pipe.model_calls, "tests": len(pipe.tests) + len(pipe.checks) + len(pipe.net_checks),
                   "commands": 0, "file_edits": 0},
        "usage": {"cost_usd": pipe.cost_usd, "tokens": pipe.usage},
        "claim_valid": claim_valid, "claim_error": claim_error,
        "n_claims": len(claim["claims"]) if claim_valid else None,
        "dataset_fingerprint": case.get("dataset_fingerprint"), "suite_build_id": case.get("suite_build_id"),
        "started": dt.datetime.fromtimestamp(started, dt.timezone.utc).isoformat(),
        **key_fields(case, prompts, schemas, params),
        # level d only: the parameters, the stages reached, and what the test interface counted
        "harness_params": params.as_dict(), "stages_done": pipe.done, "role_calls": pipe.role_calls,
        "test_interface_run_id": ti_run_id, "family_id": pipe.family_id, "test_interface": interface,
        "looks_counted": pipe.looks_counted, "looks_so_far": pipe.looks_so_far, "hurdle_applied": pipe.hurdle,
    }
    (out / "run.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("run_id", "status", "wall_seconds", "counts", "claim_valid", "n_claims",
                                               "looks_counted", "hurdle_applied", "usage")}, default=str))
    return 0 if status == "done" else 1


def main(argv=None) -> int:
    return run(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
