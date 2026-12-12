"""Parameters, prompts and schemas of a harness run, and the hashes that put them in the
comparability key. Any change to a role prompt, a role schema or a parameter gives a new key."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

ROLES = ("hypothesis", "design", "audit", "robustness")
AUDIT_VIEWS = ("full", "count")
DIRECTION_RULES = ("pre_registered", "two_sided")
# The test interface refuses a run's test once the run has this many counted looks
# (its max_looks_per_run). A refused test stops a run closed, so the parameters are checked
# against the cap before the run starts.
INTERFACE_LOOK_CAP = 20
# Most looks the conditional stage may add (pipeline.py).
MAX_CONDITIONAL_LOOKS = 6

PACKAGE_DIR = Path(__file__).resolve().parent
# prompts/ sits next to the package in the repo; the image copies it to /app/prompts
PROMPTS_DIR = Path(os.environ.get("HARNESS_PROMPTS_DIR") or PACKAGE_DIR.parent / "prompts")
# schemas/ is the repo's shared folder; the container mounts it read-only at /schemas
SCHEMAS_DIR = Path(os.environ.get("SCHEMAS_DIR") or PACKAGE_DIR.parents[2] / "schemas")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class HarnessParams:
    """The baseline: the reasoned starting point every variant is compared with."""
    max_hypotheses: int = 10
    max_tests: int = 10
    max_robustness: int = 4
    audit_view: str = "full"          # full: the audit sees every test of the run; count: only the survivors and the count
    max_output_tokens: int | None = None   # per model call; None leaves the client's default for the provider
    net_of_claims: bool = False       # the conditional stage: each surviving claim is tested net of the others
    # pre_registered: a result counts only in the direction the hypothesis stated.
    # two_sided: a result counts in either direction, and the claim takes the sign the data shows.
    direction_rule: str = "pre_registered"
    # True: a hypothesis carries a `reason`. False: the hypothesis JSON has no `reason` field at all,
    # so no later step sees one. This changes the structure of what is passed between the steps.
    hypothesis_reason: bool = True

    def __post_init__(self) -> None:
        for name in ("max_hypotheses", "max_tests", "max_robustness"):
            v = getattr(self, name)
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.max_hypotheses < 1 or self.max_tests < 1:
            raise ValueError("max_hypotheses and max_tests must be at least 1")
        if self.audit_view not in AUDIT_VIEWS:
            raise ValueError(f"audit_view must be one of {AUDIT_VIEWS}")
        if not isinstance(self.net_of_claims, bool):
            raise ValueError("net_of_claims must be true or false")
        if self.direction_rule not in DIRECTION_RULES:
            raise ValueError(f"direction_rule must be one of {DIRECTION_RULES}")
        if not isinstance(self.hypothesis_reason, bool):
            raise ValueError("hypothesis_reason must be true or false")
        budget = self.max_tests + self.max_robustness + (MAX_CONDITIONAL_LOOKS if self.net_of_claims is True else 0)
        if budget > INTERFACE_LOOK_CAP:
            raise ValueError(
                f"the parameters allow {budget} counted looks in one run (max_tests {self.max_tests} + max_robustness "
                f"{self.max_robustness}" + (f" + {MAX_CONDITIONAL_LOOKS} for net_of_claims" if self.net_of_claims is True else "")
                + f"), and the test interface refuses a run's test after {INTERFACE_LOOK_CAP}; lower one of them")
        m = self.max_output_tokens
        if m is not None and (not isinstance(m, int) or isinstance(m, bool) or m < 1):
            raise ValueError("max_output_tokens must be a positive integer or unset")

    def as_dict(self) -> dict:
        return asdict(self)

    def sha(self) -> str:
        """Hash of the parameters. A switch that was added later is left out while it is at its
        default, so adding the switch does not change this hash for a default run.

        That is all it guarantees. A run's `prompt_version` also covers the role prompts and its
        `schema_version` covers the schemas, and both did change for the baseline when
        `prompts/audit.md`, `prompts/design.md` and `schemas/spec.schema.json` were edited. Runs made
        before and after such an edit are different comparability keys, whatever this hash says."""
        body = self.as_dict()
        if not body["net_of_claims"]:
            del body["net_of_claims"]
        if body["direction_rule"] == "pre_registered":
            del body["direction_rule"]
        if body["hypothesis_reason"]:
            del body["hypothesis_reason"]
        return _sha(canonical(body))

    @classmethod
    def from_env(cls, env: dict | None = None, **overrides) -> "HarnessParams":
        """Environment first (HARNESS_MAX_HYPOTHESES, ...), then explicit overrides (the CLI flags)."""
        env = os.environ if env is None else env
        base = cls()
        vals = {}
        for name in ("max_hypotheses", "max_tests", "max_robustness"):
            raw = env.get("HARNESS_" + name.upper())
            vals[name] = int(raw) if raw not in (None, "") else getattr(base, name)
        vals["audit_view"] = env.get("HARNESS_AUDIT_VIEW") or base.audit_view
        raw = env.get("HARNESS_MAX_OUTPUT_TOKENS")
        vals["max_output_tokens"] = int(raw) if raw not in (None, "") else base.max_output_tokens
        raw = (env.get("HARNESS_NET_OF_CLAIMS") or "").strip().lower()
        if raw not in ("", "0", "1", "true", "false", "yes", "no", "on", "off"):
            raise ValueError("HARNESS_NET_OF_CLAIMS must be 1 or 0")
        vals["net_of_claims"] = raw in ("1", "true", "yes", "on") if raw else base.net_of_claims
        vals["direction_rule"] = env.get("HARNESS_DIRECTION_RULE") or base.direction_rule
        raw = (env.get("HARNESS_HYPOTHESIS_REASON") or "").strip().lower()
        if raw not in ("", "0", "1", "true", "false", "yes", "no", "on", "off"):
            raise ValueError("HARNESS_HYPOTHESIS_REASON must be 1 or 0")
        vals["hypothesis_reason"] = raw in ("1", "true", "yes", "on") if raw else base.hypothesis_reason
        vals.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**vals)


NO_REASON_PROMPT = "hypothesis_no_reason.md"


def load_prompts(directory: Path | None = None, params: HarnessParams | None = None) -> dict[str, str]:
    """The four role prompts a run uses, one per role.

    With `hypothesis_reason` off, the hypothesis role's prompt is read from hypothesis_no_reason.md in
    the same folder. The result still has one text per role, so `prompts_sha` covers the prompts the
    run sent and nothing else. That file therefore enters the hash only for a run that uses it, and a
    baseline run keeps the prompt hash it had before the file existed."""
    d = Path(directory) if directory else PROMPTS_DIR
    prompts = {role: (d / f"{role}.md").read_text() for role in ROLES}
    if params is not None and not params.hypothesis_reason:
        prompts["hypothesis"] = (d / NO_REASON_PROMPT).read_text()
    return prompts


def prompts_sha(prompts: dict[str, str]) -> str:
    return _sha(canonical({role: prompts[role] for role in ROLES}))


def prompt_version(prompts: dict[str, str], params: HarnessParams) -> str:
    """'harness:<12 hex over the role prompts>:<12 hex over the parameters>'."""
    return f"harness:{prompts_sha(prompts)[:12]}:{params.sha()[:12]}"


def hypotheses_schema_without_reason(schema: dict) -> dict:
    """The hypotheses schema with the `reason` field removed. Extra fields are refused, so under this
    schema a hypothesis that carries a reason is invalid."""
    out = json.loads(json.dumps(schema))
    item = out["properties"]["hypotheses"]["items"]
    item["required"] = [f for f in item["required"] if f != "reason"]
    item["properties"].pop("reason")
    out["title"] = out.get("title", "Hypotheses") + ", without a reason"
    out["description"] = "The hypotheses schema with no `reason` field (harness parameter hypothesis_reason off)."
    return out


def load_schemas(directory: Path | None = None, hypothesis_reason: bool = True) -> dict[str, dict]:
    """The role schemas, the test request schema and the claim schema from the shared folder.
    The design schema is derived from spec.schema.json so a designed test is a test request.
    With `hypothesis_reason` off, `hypotheses` is the schema without the `reason` field, and
    `schema_version` over the result differs from the baseline's."""
    d = Path(directory) if directory else SCHEMAS_DIR
    out = {name: json.loads((d / f"{name}.schema.json").read_text())
           for name in ("hypotheses", "audit", "robustness", "spec", "result", "claim")}
    if not hypothesis_reason:
        out["hypotheses"] = hypotheses_schema_without_reason(out["hypotheses"])
    spec_test = out["spec"]["properties"]["test"]
    out["design"] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Test plan (design role output)",
        "description": "One test per hypothesis. `test` takes the fields of the test request in spec.schema.json "
                       "that the design role may set; the harness adds run_id and case_id.",
        "type": "object", "required": ["tests"], "additionalProperties": False,
        "properties": {"tests": {"type": "array", "items": {
            "type": "object", "required": ["variable", "direction", "test"], "additionalProperties": False,
            "properties": {
                "variable": {"type": "string", "pattern": "^V[0-9]+$"},
                "direction": {"enum": ["positive", "negative"]},
                "test": {"type": "object", "required": ["kind"], "additionalProperties": False,
                         "properties": {k: spec_test["properties"][k] for k in ("kind", "n_groups", "weighting")}},
            }}}},
    }
    return out


def schema_version(schemas: dict[str, dict], claim_schema: dict | None = None) -> str:
    """'harness:<12 hex>' over the role schemas, the test request schema and the claim schema."""
    body = {name: schemas[name] for name in ("hypotheses", "design", "audit", "robustness", "spec", "result")}
    body["claim"] = claim_schema if claim_schema is not None else schemas["claim"]
    return "harness:" + _sha(canonical(body))[:12]
