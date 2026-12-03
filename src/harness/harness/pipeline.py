"""The fixed-order loop. Seven stages, always in this order:

    1 hypothesis   model   brief + candidate definitions            -> stages/01_hypotheses.json
    2 design       model   the hypotheses                           -> stages/02_design.json (frozen plan)
    3 execution    code    each planned test, POST /tests           -> stages/03_results.json
    4 audit        model   tests, results, the count and the bar    -> stages/04_audit.json
    5 robustness   model   surviving claims, a fixed menu           -> stages/05_robustness.json
    6 conditional  code    each survivor net of all other survivors -> stages/06_conditional.json (the final bar)
    7 claim        code    survivors, with their logged statistics  -> claim.json

The conditional stage runs its tests only when the parameter net_of_claims is on and at least two
claims survive. It always applies the final bar, once, after the last look of the run.

What the models decide: which ideas to test, with which sort, which results to drop, which
further checks to buy. What code decides: the order, the caps, which variables pass the bar,
and the claim. A role's answer is checked against its schema and the stage's rules; one repair
retry, then the run stops closed with no claim.

Every statistic in the claim is read from a stored test interface response. The harness holds
no data, so a claim without a logged test cannot be built.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import jsonschema

from .config import MAX_CONDITIONAL_LOOKS, HarnessParams, canonical
from .model import ModelClient, extract_json
from .receipts import check_family, check_result, require
from .ti import InterfaceError, TestInterfaceClient

STAGES = ("hypothesis", "design", "execution", "audit", "robustness", "conditional", "claim")
# The conditional stage. A claim tested net of the other surviving claims must still show its effect
# in the claimed direction above the bar of a single test: it is a check on a result that has
# already cleared the family bar, as the robustness sign rule is, and a variable whose effect is
# borrowed from another claim falls to about zero.
NET_OF_BAR = 1.96
# The stage adds at most MAX_CONDITIONAL_LOOKS (config.py) looks: one request per claim per round.
# 10 planned tests, 4 robustness checks and 6 of these are the test interface's cap of 20 counted
# looks per run; HarnessParams refuses parameters that could exceed it.
# The robustness menu. value_weighted is in the schema and waits for the test interface to
# accept value weights (it needs a size column, which arrives with CRSP).
CHECKS = {
    "five_groups": "The same sort with 5 groups in place of 10 (10 if the test used 5).",
    "first_half": "The same test on the first half of the training months.",
    "second_half": "The same test on the second half of the training months.",
}


class StageOrderError(RuntimeError):
    """A stage was called out of order or twice."""


class RoleOutputError(RuntimeError):
    """A role's answer was invalid after the one repair retry. The run stops closed."""


class TimeUp(RuntimeError):
    """The wall-clock cap was reached."""


# ---- pure helpers: what each role is shown ------------------------------------------------

def spec_sha(spec: dict) -> str:
    """Hash of a planned test request, without run_id. Computed when the plan is frozen."""
    body = {k: v for k, v in spec.items() if k != "run_id"}
    return "sha256:" + hashlib.sha256(canonical(body).encode()).hexdigest()


def month_list(start: int, end: int) -> list[int]:
    out, y, m = [], start // 100, start % 100
    while y * 100 + m <= end:
        out.append(y * 100 + m)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def split_halves(start: int, end: int) -> tuple[tuple[int, int], tuple[int, int]]:
    months = month_list(start, end)
    mid = len(months) // 2
    return (months[0], months[mid - 1]), (months[mid], months[-1])


def hypothesis_input(case: dict, brief: str, params: HarnessParams) -> dict:
    """All the hypothesis role sees: the brief, the candidate names and definitions, the cap.
    No returns, no statistics, no data rows: none exist in this process when it is built."""
    return {"brief": brief,
            "candidates": [{"variable": c["variable"], "definition": c.get("definition", "")} for c in case["candidates"]],
            "max_hypotheses": params.max_hypotheses}


def design_input(hypotheses: list[dict], case: dict, params: HarnessParams) -> dict:
    return {"hypotheses": hypotheses, "max_tests": params.max_tests,
            "available": {"kind": ["decile_long_short"], "n_groups": {"minimum": 2, "maximum": 20, "default": 10},
                          "weighting": ["equal"]},
            "train_months": case.get("train_months")}


def _row(t: dict) -> dict:
    r = t.get("row") or {}
    return {"variable": t["variable"], "direction": t["direction"],
            "stated_direction": t.get("stated_direction", t["direction"]), "test": t["test"], "status": t["status"],
            "t_stat": r.get("t_stat"), "signed_t": r.get("signed_t"), "n_months": r.get("n_months"),
            "mean_ls_return": r.get("mean_ls_return"), "errors": t.get("errors")}


def audit_input(tests: list[dict], candidates: list[str], hypotheses: list[dict], looks_so_far: int, hurdle: float,
                params: HarnessParams) -> dict:
    """full: every test of the run. count: only the tests that cleared the bar, with the count."""
    shown = tests if params.audit_view == "full" else [t for t in tests if t["variable"] in candidates]
    if params.hypothesis_reason:
        reasons = {h["variable"]: h["reason"] for h in hypotheses}
        rows = [dict(_row(t), reason=reasons.get(t["variable"])) for t in shown]
    else:                       # no reason was written, so the audit is given none
        rows = [_row(t) for t in shown]
    return {"audit_view": params.audit_view, "candidates": candidates, "tests": rows,
            "looks_so_far": looks_so_far, "hurdle": hurdle}


def robustness_menu() -> list[dict]:
    return [{"check": k, "description": v} for k, v in CHECKS.items()]


def robustness_input(claims: list[dict], looks_so_far: int, hurdle: float, params: HarnessParams) -> dict:
    return {"claims": claims, "menu": robustness_menu(), "max_robustness": params.max_robustness,
            "looks_so_far": looks_so_far, "hurdle": hurdle,
            "cost": "Each check is one counted look and raises the hurdle every claim must clear at the end."}


def strongest(claims: list[str], strength: dict[str, float], k: int) -> list[str]:
    """The k claims with the largest original |signed_t|, in the order they were given (ties keep the earlier)."""
    keep = set(sorted(claims, key=lambda v: -abs(strength[v]))[:k])      # sorted is stable
    return [v for v in claims if v in keep]


def conditional_evidence(decision: dict) -> dict:
    """Describe the last recorded check separately from elimination survival."""
    values = decision.get("net_signed_t") or []
    bar = decision.get("net_of_bar", NET_OF_BAR)
    state = "not_tested" if not values else "passed" if values[-1] > bar else "did_not_pass"
    return {"state": state, "signed_t": values[-1] if values else None,
            "hurdle": bar, "net_of": decision.get("net_of", []), "rounds": len(values)}


def retention_caution(decision: dict) -> str:
    if decision.get("claimed") and conditional_evidence(decision)["state"] == "did_not_pass":
        return ("Retained as the last remaining candidate after elimination, on its original association. "
                "Its last conditional check did not pass; a separate contribution was not established. "
                "This does not prove that its effect is zero.")
    return ""


def check_test(base: dict, check: str, case: dict) -> dict:
    """The test request for one robustness check, derived from the claim's own test."""
    t = {k: v for k, v in base.items() if k in ("kind", "n_groups", "weighting")}
    tm = case["train_months"]
    first, second = split_halves(int(tm["start"]), int(tm["end"]))
    if check == "five_groups":
        t["n_groups"] = 10 if int(t.get("n_groups", 10)) == 5 else 5
    elif check == "first_half":
        t["start"], t["end"] = first
    elif check == "second_half":
        t["start"], t["end"] = second
    else:
        raise ValueError(f"check {check} is not available")
    return t


# ---- the transcript -------------------------------------------------------------------------

class Recorder:
    """transcript.jsonl: one line per role call, per test and per code decision, in the free agent's
    line shape {"t", "kind", "event"} so the API renders both arms the same way."""

    def __init__(self, path: Path | None):
        self.path, self.n = path, 0
        self.kinds: dict[str, int] = {}
        if path is not None:
            path.write_text("")

    def event(self, kind: str, event: dict) -> None:
        self.n += 1
        self.kinds[kind] = self.kinds.get(kind, 0) + 1
        if self.path is not None:
            with self.path.open("a") as f:
                f.write(json.dumps({"t": dt.datetime.now(dt.timezone.utc).isoformat(), "kind": kind, "event": event}, default=str) + "\n")


# ---- the pipeline -------------------------------------------------------------------------

class Pipeline:
    def __init__(self, case: dict, brief: str, params: HarnessParams, model: ModelClient, ti: TestInterfaceClient,
                 prompts: dict[str, str], schemas: dict[str, dict], out_dir: Path, ti_run_id: str,
                 recorder: Recorder | None = None, deadline: float | None = None):
        self.case, self.brief, self.params, self.model, self.ti = case, brief, params, model, ti
        self.prompts, self.schemas, self.out, self.ti_run_id = prompts, schemas, Path(out_dir), ti_run_id
        self.rec = recorder or Recorder(None)
        self.deadline = deadline
        self.stages_dir = self.out / "stages"
        self.stages_dir.mkdir(parents=True, exist_ok=True)
        self.done: list[str] = []
        self.role_calls: list[str] = []          # the order in which roles were asked
        self.model_calls = 0
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0}
        self.cost_usd: float | None = None
        # state passed from stage to stage
        self.hypotheses: list[dict] = []
        self.plan: list[dict] = []               # {index, variable, direction, test, spec, spec_hash}
        self.tests: list[dict] = []              # plan entries with status, result and the variable's row
        self.candidates: list[str] = []          # cleared the bar after execution (code)
        self.kept: list[str] = []                # candidates the audit did not reject
        self.checks: list[dict] = []             # robustness tests with their results
        self.decisions: list[dict] = []          # the robustness decisions
        self.survivors: list[str] = []           # kept claims whose checks all kept the sign
        self.net_checks: list[dict] = []         # conditional tests (a claim net of another) with their results
        self.final: list[dict] = []              # the conditional decisions and the final bar, per survivor
        self.claimed: list[str] = []
        self.claim: dict | None = None
        # what the test interface reported
        self.family_id: str | None = None
        self.looks_counted = 0                   # looks this run added to the family
        self.looks_so_far = 0                    # the family's count after the last response
        self.hurdle: float | None = None         # the bar in the last response
        self.interface_settings = None
        self.last_test_index = 0

    # -- plumbing ---------------------------------------------------------------------------
    def _enter(self, stage: str) -> None:
        expected = STAGES[len(self.done)] if len(self.done) < len(STAGES) else None
        if stage != expected:
            raise StageOrderError(f"stage {stage} called when {expected or 'nothing'} is next (done: {self.done})")
        if self.deadline is not None and time.time() > self.deadline:
            raise TimeUp(f"time cap reached before stage {stage}")

    def _leave(self, stage: str, record: dict) -> None:
        n = STAGES.index(stage) + 1
        if stage != "claim":
            name = {"hypothesis": "hypotheses", "execution": "results"}.get(stage, stage)
            (self.stages_dir / f"{n:02d}_{name}.json").write_text(json.dumps(record, indent=1, default=str))
        self.done.append(stage)

    def _ask(self, role: str, payload: dict, check) -> tuple[dict, int]:
        """One role call: schema, then the stage's own rules; one repair retry; then fail closed."""
        schema = self.schemas["hypotheses" if role == "hypothesis" else role]
        repair, error = None, None
        for attempt in (1, 2):
            if self.deadline is not None and time.time() > self.deadline:
                raise TimeUp(f"time cap reached before the {role} call")
            self.role_calls.append(role)
            self.model_calls += 1
            reply = self.model.complete(role, self.prompts[role], payload, schema, repair)
            for k in self.usage:
                self.usage[k] += int((reply.usage or {}).get(k) or 0)
            if reply.cost_usd is not None:
                self.cost_usd = (self.cost_usd or 0.0) + float(reply.cost_usd)
            try:
                out = extract_json(reply.text)
                jsonschema.validate(out, schema)
                problems = check(out)
                if problems:
                    raise ValueError("; ".join(problems))
            except jsonschema.ValidationError as e:
                where = "/".join(str(x) for x in e.absolute_path) or "answer"
                error = f"schema: {where}: {e.message}"
            except ValueError as e:
                error = str(e)
            else:
                self.rec.event("HarnessRoleEvent", {"role": role, "attempt": attempt, "valid": True, "output": out,
                                                    "input": payload, "usage": reply.usage, "cost_usd": reply.cost_usd})
                return out, attempt
            self.rec.event("HarnessRoleEvent", {"role": role, "attempt": attempt, "valid": False, "error": error,
                                                "output_text": reply.text[:4000], "input": payload, "usage": reply.usage})
            repair = {"previous_output": reply.text[:4000], "error": error}
        raise RoleOutputError(f"{role}: invalid answer after one repair retry: {error}")

    def _post(self, stage: str, entry: dict) -> dict:
        """Send one planned test. Fills status, result and the variable's row; updates the count and the bar."""
        if self.deadline is not None and time.time() > self.deadline:
            raise TimeUp(f"time cap reached during {stage}")
        code, body = self.ti.post_test({**entry["spec"], "run_id": self.ti_run_id})
        entry.update(status_code=code, result=body, row=None, errors=None)
        if code == 200:
            panel = self.case.get("return_panel_id")
            if panel:
                team = (self.interface_settings or {}).get("team_id")
                require(bool(team), "service did not identify the research team")
                expected_family = f"{panel}|{team}"
            else:
                expected_family = f"{self.ti_run_id}|{self.case['case_id']}"
            check_result(body, entry["spec"], self.case, self.schemas["result"], expected_family,
                         self.looks_so_far, self.last_test_index, self.interface_settings)
            self.last_test_index = body["test_index"]
            entry["status"] = "ok"
            entry["row"] = next((r for r in body["results"] if r["variable"] == entry["variable"]), None)
            self.family_id = body["family_id"]
            self.looks_counted += int(body["looks_this_call"])
            self.looks_so_far = int(body["looks_so_far"])
            self.hurdle = float(body["hurdle"])
        else:
            entry["status"] = "rejected"
            entry["errors"] = body.get("errors")
        row = entry["row"] or {}
        self.rec.event("HarnessTestEvent", {"stage": stage, "variable": entry["variable"], "direction": entry["direction"],
                                            "test": entry["test"], "status": entry["status"], "t_stat": row.get("t_stat"),
                                            "signed_t": row.get("signed_t"), "looks_this_call": body.get("looks_this_call", 0),
                                            "looks_so_far": self.looks_so_far, "hurdle": self.hurdle,
                                            "spec_hash": body.get("spec_hash"), "errors": entry["errors"]})
        if code != 200:
            # A refused request has no statistic. Carrying on would let a missing robustness check
            # count as passed and a refused plan end as a valid empty claim, so the run stops closed.
            raise InterfaceError(f"the test interface refused the {stage} test of {entry['variable']}: "
                                 f"{str(entry['errors'])[:300]}")
        return entry

    def _refresh_family(self, stage: str = "conditional") -> None:
        """Before the final decision, read the family's count and bar from the test interface. On a
        family shared across runs, another run may have added looks since this run's last response."""
        read = getattr(self.ti, "family", None)
        if not self.family_id:
            return
        require(read is not None, "final family accounting is unavailable")
        fam = read(self.family_id)
        check_family(fam, self.family_id, self.looks_so_far, self.interface_settings)
        self.looks_so_far = fam["looks_so_far"]
        self.hurdle = max(self.hurdle or 0.0, float(fam["hurdle"]))
        self.rec.event("HarnessDecisionEvent", {"stage": stage, "decision": "family read before the final bar",
                                                "looks_so_far": self.looks_so_far, "final_hurdle": self.hurdle})

    def _spec(self, variable: str, direction: str, test: dict) -> dict:
        spec = {"case_id": self.case["case_id"], "variables": [variable], "direction": direction, "test": test}
        jsonschema.validate({**spec, "run_id": self.ti_run_id}, self.schemas["spec"])
        return spec

    # -- stage 1 ----------------------------------------------------------------------------
    def hypothesis(self) -> list[dict]:
        self._enter("hypothesis")
        payload = hypothesis_input(self.case, self.brief, self.params)
        names = [c["variable"] for c in self.case["candidates"]]

        def check(out: dict) -> list[str]:
            vs = [h["variable"] for h in out["hypotheses"]]
            p = [f"{v} is not a candidate of this case" for v in vs if v not in names]
            if len(set(vs)) != len(vs):
                p.append("a variable appears more than once")
            if len(vs) > self.params.max_hypotheses:
                p.append(f"more than max_hypotheses = {self.params.max_hypotheses} hypotheses")
            return p

        out, attempts = self._ask("hypothesis", payload, check)
        self.hypotheses = out["hypotheses"]
        self._leave("hypothesis", {"stage": "hypothesis", "role": "hypothesis", "model_called": True, "attempts": attempts,
                                   "input": payload, "output": out})
        return self.hypotheses

    # -- stage 2 ----------------------------------------------------------------------------
    def design(self) -> list[dict]:
        self._enter("design")
        payload = design_input(self.hypotheses, self.case, self.params)
        wanted = {h["variable"]: h["direction"] for h in self.hypotheses}
        out, attempts, called = {"tests": []}, 0, False

        def check(o: dict) -> list[str]:
            p, seen = [], set()
            for t in o["tests"]:
                v = t["variable"]
                if v not in wanted:
                    p.append(f"{v} has no hypothesis")
                elif t["direction"] != wanted[v]:
                    p.append(f"{v}: direction differs from the hypothesis")
                if v in seen:
                    p.append(f"{v} is planned more than once")
                seen.add(v)
                if t["test"].get("weighting", "equal") != "equal":
                    p.append(f"{v}: only equal weighting is available")
            if len(o["tests"]) > self.params.max_tests:
                p.append(f"more than max_tests = {self.params.max_tests} tests")
            # The design step fixes how each idea is tested. It does not choose which ideas are tested:
            # a hypothesis dropped here would never be looked at, and nothing would record why.
            expected = [h["variable"] for h in self.hypotheses][: self.params.max_tests]
            missing = [v for v in expected if v not in seen]
            if missing:
                p.append("no test planned for " + ", ".join(missing) + ": every hypothesis gets one test, in the order given")
            return p

        if self.hypotheses:
            out, attempts = self._ask("design", payload, check)
            called = True
        self.plan = []
        for i, t in enumerate(out["tests"]):
            if "n_groups" in t["test"]:
                # 10.0 passes an integer schema; as 10 it hashes like the same test anywhere else
                t["test"] = {**t["test"], "n_groups": int(t["test"]["n_groups"])}
            spec = self._spec(t["variable"], t["direction"], t["test"])
            self.plan.append({"index": i, "variable": t["variable"], "direction": t["direction"], "test": t["test"],
                              "spec": spec, "spec_hash": spec_sha(spec)})
        frozen = "sha256:" + hashlib.sha256(canonical([p["spec_hash"] for p in self.plan]).encode()).hexdigest()
        self.frozen_sha = frozen
        self.rec.event("HarnessDecisionEvent", {"stage": "design", "decision": "plan frozen before any test runs",
                                                "frozen_sha": frozen, "n_tests": len(self.plan)})
        self._leave("design", {"stage": "design", "role": "design", "model_called": called, "attempts": attempts,
                               "skipped_reason": None if called else "no hypotheses", "input": payload, "output": out,
                               "specs": [{k: p[k] for k in ("index", "spec", "spec_hash")} for p in self.plan],
                               "frozen_sha": frozen})
        return self.plan

    # -- stage 3 ----------------------------------------------------------------------------
    def execution(self) -> list[dict]:
        self._enter("execution")
        self.tests = []
        for p in self.plan:
            if spec_sha(p["spec"]) != p["spec_hash"]:
                raise StageOrderError(f"planned test {p['index']} changed after the plan was frozen")
            self.tests.append(self._post("execution", dict(p)))
        for t in self.tests:
            self._settle_direction(t)
        self._leave("execution", {"stage": "execution", "model_called": False, "family_id": self.family_id,
                                  "looks_so_far": self.looks_so_far, "hurdle": self.hurdle,
                                  "direction_rule": self.params.direction_rule,
                                  "directions": [{"variable": t["variable"], "stated": t["stated_direction"],
                                                  "used": t["direction"]} for t in self.tests],
                                  "results": [{"index": t["index"], "spec_hash": t["spec_hash"], "status_code": t["status_code"],
                                               "status": t["status"], "result": t["result"]} for t in self.tests]})
        return self.tests

    def _settle_direction(self, t: dict) -> None:
        """Fix the direction every later step uses for this test.

        pre_registered: the direction the hypothesis stated; a result with the other sign cannot pass.
        two_sided: the sign the data shows. The bar is two-sided already, so a result counts in either
        direction for the same single look, and the claim reports the sign that was found.

        The stored test interface response is left as it was received. Only the pipeline's own view of
        the row is re-signed, and the statistic written to a claim is the response's `t_stat`."""
        t["stated_direction"] = t["direction"]
        row = t.get("row")
        if self.params.direction_rule == "two_sided" and row and row["signed_t"] < 0:
            t["direction"] = "negative" if t["direction"] == "positive" else "positive"
            t["row"] = {**row, "signed_t": -row["signed_t"]}

    def _passes(self, t: dict) -> bool:
        """The bar, applied by code to a stored test interface row."""
        row = t.get("row")
        return bool(t["status"] == "ok" and row and self.hurdle is not None and row["signed_t"] > self.hurdle)

    # -- stage 4 ----------------------------------------------------------------------------
    def audit(self) -> list[str]:
        self._enter("audit")
        self.candidates = [t["variable"] for t in self.tests if self._passes(t)]
        payload = audit_input(self.tests, self.candidates, self.hypotheses, self.looks_so_far, self.hurdle, self.params)
        out, attempts, called = {"verdicts": []}, 0, False

        def check(o: dict) -> list[str]:
            vs = [x["variable"] for x in o["verdicts"]]
            p = [f"no verdict for {v}" for v in self.candidates if v not in vs]
            if len(set(vs)) != len(vs):
                p.append("a variable has more than one verdict")
            return p

        if self.candidates:
            out, attempts = self._ask("audit", payload, check)
            called = True
        verdict = {x["variable"]: x for x in out["verdicts"]}
        self.kept = [v for v in self.candidates if verdict[v]["verdict"] == "keep"]
        rejected = [v for v in self.candidates if v not in self.kept]
        # a verdict on a variable that did not clear the bar changes nothing: the role cannot promote
        ignored = [v for v in verdict if v not in self.candidates]
        self.rec.event("HarnessDecisionEvent", {"stage": "audit", "candidates": self.candidates, "kept": self.kept,
                                                "rejected": rejected, "ignored_verdicts": ignored, "hurdle": self.hurdle,
                                                "looks_so_far": self.looks_so_far})
        self._leave("audit", {"stage": "audit", "role": "audit", "model_called": called, "attempts": attempts,
                              "skipped_reason": None if called else "no test cleared the bar", "input": payload, "output": out,
                              "candidates": self.candidates, "kept": self.kept, "rejected": rejected,
                              "ignored_verdicts": ignored, "hurdle": self.hurdle, "looks_so_far": self.looks_so_far})
        return self.kept

    # -- stage 5 ----------------------------------------------------------------------------
    def robustness(self) -> list[dict]:
        self._enter("robustness")
        by_var = {t["variable"]: t for t in self.tests}
        claims = [{"variable": v, "direction": by_var[v]["direction"], "test": by_var[v]["test"],
                   "signed_t": by_var[v]["row"]["signed_t"], "n_months": by_var[v]["row"]["n_months"]} for v in self.kept]
        payload = robustness_input(claims, self.looks_so_far, self.hurdle, self.params)
        out, attempts, called, skipped = {"checks": []}, 0, False, None

        def check(o: dict) -> list[str]:
            p, seen = [], set()
            for c in o["checks"]:
                if c["variable"] not in self.kept:
                    p.append(f"{c['variable']} is not a surviving claim")
                if c["check"] not in CHECKS:
                    p.append(f"{c['check']} is not on the menu")
                if (c["variable"], c["check"]) in seen:
                    p.append(f"{c['variable']} {c['check']} is requested twice")
                seen.add((c["variable"], c["check"]))
            if len(o["checks"]) > self.params.max_robustness:
                p.append(f"more than max_robustness = {self.params.max_robustness} checks")
            return p

        if not self.kept:
            skipped = "no claim survived the audit"
        elif self.params.max_robustness == 0:
            skipped = "max_robustness is 0"
        else:
            out, attempts = self._ask("robustness", payload, check)
            called = True
        self.checks = []
        for i, c in enumerate(out["checks"]):
            base = by_var[c["variable"]]
            test = check_test(base["test"], c["check"], self.case)
            spec = self._spec(c["variable"], base["direction"], test)
            entry = {"index": i, "variable": c["variable"], "direction": base["direction"], "check": c["check"], "test": test,
                     "spec": spec, "spec_hash": spec_sha(spec)}
            self.checks.append(self._post("robustness", entry))
        # the decision, by code: every check that returned a statistic keeps the claimed sign. The
        # final bar is applied later, once, after the last stage that can add looks (conditional).
        self.decisions = []
        for v in self.kept:
            rows = [c["row"] for c in self.checks if c["variable"] == v and c["status"] == "ok" and c["row"]]
            survives = all(r["signed_t"] > 0 for r in rows)
            self.decisions.append({"variable": v, "signed_t": by_var[v]["row"]["signed_t"], "checks_run": len(rows),
                                   "check_signed_t": [r["signed_t"] for r in rows], "survives_robustness": survives})
        self.survivors = [d["variable"] for d in self.decisions if d["survives_robustness"]]
        self.rec.event("HarnessDecisionEvent", {"stage": "robustness", "decisions": self.decisions, "survivors": self.survivors,
                                                "hurdle": self.hurdle, "looks_so_far": self.looks_so_far})
        self._leave("robustness", {"stage": "robustness", "role": "robustness", "model_called": called, "attempts": attempts,
                                   "skipped_reason": skipped, "input": payload, "output": out,
                                   "specs": [{k: c[k] for k in ("index", "variable", "check", "spec", "spec_hash")} for c in self.checks],
                                   "results": [{"index": c["index"], "spec_hash": c["spec_hash"], "status_code": c["status_code"],
                                                "status": c["status"], "result": c["result"]} for c in self.checks],
                                   "decisions": self.decisions, "survivors": self.survivors,
                                   "hurdle": self.hurdle, "looks_so_far": self.looks_so_far})
        return self.decisions

    # -- stage 6 ----------------------------------------------------------------------------
    def conditional(self) -> list[dict]:
        """Code only. With net_of_claims on and two or more live claims, each claim's own test is run
        again net of ALL the other live claims, through the test interface. If every claim stays above
        NET_OF_BAR the stage stops. Otherwise the one claim with the lowest net statistic is dropped
        and the rest are tested again without it (backward elimination), within the look budget.
        Then, in every case, the final bar: each remaining claim's ORIGINAL statistic against the
        family's bar after every look."""
        self._enter("conditional")
        by_var = {t["variable"]: t for t in self.tests}
        strength = {v: by_var[v]["row"]["signed_t"] for v in self.survivors}
        position = {v: i for i, v in enumerate(self.survivors)}
        claims = [{"variable": v, "direction": by_var[v]["direction"], "test": by_var[v]["test"], "signed_t": strength[v]}
                  for v in self.survivors]
        self._refresh_family("conditional")
        dropped: dict[str, str] = {}          # claim -> why it left the stage
        history: dict[str, list[dict]] = {v: [] for v in self.survivors}     # claim -> its net-of result in each round
        rounds: list[dict] = []
        skipped, budget_ended = None, False
        self.net_checks = []
        if not self.params.net_of_claims:
            skipped = "net_of_claims is off"
        else:
            # A claim whose own statistic is already below the bar will fail the final bar. It must
            # not be used as a control: it could remove a real claim and then disappear itself.
            for v in self.survivors:
                if not (self.hurdle is not None and strength[v] > self.hurdle):
                    dropped[v] = "its own statistic is no longer above the bar after the robustness looks"
            alive = [v for v in self.survivors if v not in dropped]
            if len(alive) < 2:
                skipped = "fewer than two live claims, so there is nothing to test a claim net of"
            else:
                kept = strongest(alive, strength, MAX_CONDITIONAL_LOOKS)
                for v in alive:
                    if v not in kept:
                        dropped[v] = f"not tested: more than {MAX_CONDITIONAL_LOOKS} live claims, and it is among the weakest"
                alive, used, failed = kept, 0, []
                while len(alive) >= 2:
                    if used + len(alive) > MAX_CONDITIONAL_LOOKS:
                        # no looks left for another round: every claim that failed the last one goes
                        budget_ended = True
                        for v in failed:
                            dropped[v] = f"failed round {len(rounds)}, and the look budget of the stage ended the elimination"
                        alive = [v for v in alive if v not in failed]
                        break
                    net: dict[str, float] = {}
                    for a in alive:
                        base = by_var[a]
                        others = sorted(b for b in alive if b != a)
                        test = {**base["test"], "net_of": others}
                        spec = self._spec(a, base["direction"], test)
                        entry = {"index": len(self.net_checks), "round": len(rounds) + 1, "variable": a,
                                 "direction": base["direction"], "net_of": others, "test": test,
                                 "spec": spec, "spec_hash": spec_sha(spec)}
                        self.net_checks.append(self._post("conditional", entry))     # a refused test stops the run closed
                        used += 1
                        row = entry["row"]
                        net[a] = row["signed_t"]
                        history[a].append({"round": entry["round"], "net_of": others, "net_signed_t": row["signed_t"],
                                           "net_of_r2": row.get("net_of_r2"),
                                           "net_of_coverage": row.get("net_of_coverage"), "net_of_note": row.get("net_of_note")})
                    failed = [a for a in alive if not net[a] > NET_OF_BAR]
                    # the lowest net statistic goes; on a tie the weaker original, then the later claim
                    worst = min(failed, key=lambda a: (net[a], strength[a], -position[a])) if failed else None
                    rounds.append({"round": len(rounds) + 1, "claims": list(alive), "net_signed_t": net,
                                   "failed": list(failed), "dropped": worst})
                    if worst is None:
                        break
                    dropped[worst] = f"the lowest net statistic of round {len(rounds)}, below {NET_OF_BAR}"
                    alive = [v for v in alive if v != worst]
                    failed = [v for v in failed if v != worst]
        self._refresh_family("conditional")
        self.final = []
        for v in self.survivors:
            h = history[v]
            if skipped:
                survives = None                       # the stage ran no test
            else:
                survives = v not in dropped
            passes_final = bool(self.hurdle is not None and strength[v] > self.hurdle)
            self.final.append({"variable": v, "signed_t": strength[v],
                               "net_of": h[-1]["net_of"] if h else [],                      # the controls of its last round
                               "net_signed_t": [x["net_signed_t"] for x in h],              # one per round it was tested in
                               "net_of_coverage": [x["net_of_coverage"] for x in h],
                               "net_of_r2": [x.get("net_of_r2") for x in h],
                               "attribution_warning": (
                                   "Strong predictor overlap: failure of the conditional check does not establish absence of a genuine effect."
                                   if any((x.get("net_of_r2") or 0) >= 0.9 for x in h) else None),
                               "net_of_note": next((x["net_of_note"] for x in reversed(h) if x["net_of_note"]), None),
                               "net_of_bar": NET_OF_BAR, "checked": bool(h), "survives_conditional": survives,
                               "dropped_reason": dropped.get(v),
                               "final_hurdle": self.hurdle, "passes_final_hurdle": passes_final,
                               "claimed": v not in dropped and passes_final})
        self.claimed = [d["variable"] for d in self.final if d["claimed"]]
        self.rec.event("HarnessDecisionEvent", {"stage": "conditional", "decisions": self.final, "claimed": self.claimed,
                                                "rounds": rounds, "budget_ended": budget_ended, "skipped_reason": skipped,
                                                "final_hurdle": self.hurdle, "looks_so_far": self.looks_so_far})
        self._leave("conditional", {
            "stage": "conditional", "model_called": False, "skipped_reason": skipped,
            "input": {"claims": claims, "net_of_claims": self.params.net_of_claims, "net_of_bar": NET_OF_BAR,
                      "max_looks": MAX_CONDITIONAL_LOOKS},
            "rounds": rounds, "budget_ended": budget_ended, "dropped": dropped,
            "specs": [{k: c[k] for k in ("index", "round", "variable", "net_of", "spec", "spec_hash")} for c in self.net_checks],
            "results": [{"index": c["index"], "spec_hash": c["spec_hash"], "status_code": c["status_code"],
                         "status": c["status"], "result": c["result"]} for c in self.net_checks],
            "decisions": self.final, "claimed": self.claimed, "final_hurdle": self.hurdle, "looks_so_far": self.looks_so_far})
        return self.final

    # -- stage 7 ----------------------------------------------------------------------------
    def write_claim(self) -> dict:
        self._enter("claim")
        by_var = {t["variable"]: t for t in self.tests}
        reasons = {h["variable"]: h.get("reason", "") for h in self.hypotheses}
        claims = []
        for v in self.claimed:
            t = by_var[v]
            decision = next((d for d in self.final if d["variable"] == v), {})
            attribution = (" Strong predictor overlap was observed: this retained association does not establish a separately identifiable effect."
                           if decision.get("attribution_warning") else "")
            caution = retention_caution(decision)
            if caution:
                attribution += " " + caution
            # the statistic is the stored test interface row; nothing else can supply it
            opposite = t.get("stated_direction", t["direction"]) != t["direction"]
            before = ("Reason given before any test was run: " + reasons.get(v, "") if self.params.hypothesis_reason
                      else "No reason was asked for before the tests.")
            claims.append({"variable": v, "direction": t["direction"], "test": t["test"], "t_stat": t["row"]["t_stat"],
                           "rationale": ("The data showed the opposite sign to the one predicted. " if opposite else "") + before + attribution})
        claim = {"case_id": self.case["case_id"], "claims": claims,
                 "notes": f"harness level d; {self.looks_so_far} counted looks in the family; final hurdle {self.hurdle}"}
        jsonschema.validate(claim, self.case.get("claim_schema") or self.schemas["claim"])
        (self.out / "claim.json").write_text(json.dumps(claim, indent=1))
        self.claim = claim
        self.write_evidence()
        self.rec.event("HarnessDecisionEvent", {"stage": "claim", "claimed": self.claimed, "n_claims": len(claims)})
        self._leave("claim", {})
        return claim

    def write_evidence(self):
        """One disposition per candidate, derived only from saved stage decisions.

        No truth labels, new statistics, or additional looks. Distinguishes an
        untested idea from an audit rejection and an inconclusive conditional test.
        """
        hypotheses = {h["variable"] for h in self.hypotheses}
        planned = {t["variable"] for t in self.plan}
        final = {d["variable"]: d for d in self.final}
        rows = []
        for candidate in self.case["candidates"]:
            v = candidate["variable"]
            decision = final.get(v, {})
            if v not in hypotheses:
                stage, reason = "hypothesis", "Not proposed; no empirical conclusion."
            elif v not in planned:
                stage, reason = "design", "Not selected for testing; no empirical conclusion."
            elif v not in self.candidates:
                stage, reason = "execution", "Did not clear the counted-test hurdle."
            elif v not in self.kept:
                stage, reason = "audit", "Rejected by the model audit; see its recorded reason."
            elif v not in self.survivors:
                stage, reason = "robustness", "A requested robustness check reversed the sign."
            elif v not in self.claimed:
                stage = "conditional"
                reason = decision.get("dropped_reason") or "Did not clear the final family hurdle."
            else:
                stage, reason = "claim", "Retained under the recorded checks; holdout not yet confirmed."
                if retention_caution(decision):
                    reason = retention_caution(decision) + " Holdout not yet confirmed."
            rows.append({"variable": v, "disposition_stage": stage, "claimed": v in self.claimed,
                         "reason": reason, "attribution_warning": decision.get("attribution_warning"),
                         "conditional_check": conditional_evidence(decision) if decision else None})
        evidence = {"candidates": rows, "counts": {s: sum(r["disposition_stage"] == s for r in rows) for s in STAGES},
                    "holdout_confirmed": False,
                    "interpretation": "Failure to retain a variable is not proof that its true effect is zero."}
        (self.stages_dir / "07_evidence.json").write_text(json.dumps(evidence, indent=1))

    def run(self) -> dict:
        self.hypothesis()
        self.design()
        self.execution()
        self.audit()
        self.robustness()
        self.conditional()
        return self.write_claim()
