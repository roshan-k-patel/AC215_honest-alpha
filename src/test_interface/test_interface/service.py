"""One test call: validate, count, compute, log, return. The statistic is the generator's
`stats.long_short`, so a call and the answer key's oracle agree exactly.

Counting (docs/test-interface-proposal.md, decisions of 21 Oct):
  * one look per candidate variable in the request; controls count nothing;
  * `net_of` names up to five other candidates of the case; the tested variable is then sorted
    net of them (conditional.py). It is a different test: its own spec_hash, its own look. It is
    refused, uncounted, when a variable has too few distinct values or a control has no variation,
    and it returns zero when the controls explain the tested variable completely;
  * an identical spec_hash in the same family is served from the stored result and counts zero;
  * a rejected request is logged and counts zero: among others, any non-empty control set
    (controls are not applied at MS2, so a control set would be the same test counted again)
    and any variable with fewer than min_months monthly spreads (no t-statistic exists);
  * the family is '<return_panel_id>|<team_id>' for user datasets (across runs and re-uploads)
    and '<run_id>|<case_id>' for eval cases (each agent instance starts blank);
  * the hurdle is two-sided Bonferroni at alpha on the family's running count.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass

import jsonschema
import numpy as np
from generator.stats import bonferroni_hurdle, long_short

from . import INTERFACE_VERSION
from .cases import Case, CaseStore
from .conditional import FULLY_EXPLAINED_NOTE, FULLY_EXPLAINED_R2, MIN_DISTINCT, net_of
from .config import Settings
from .log import FamilyInfo, TestLog, TestRow

TEST_DEFAULTS = {"kind": "decile_long_short", "n_groups": 10, "weighting": "equal", "controls": []}


class Rejected(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass
class Outcome:
    status_code: int
    body: dict


def canonical_spec(spec: dict, case: Case) -> dict:
    """The validated spec with defaults filled and run_id removed; what spec_hash is computed on."""
    t = {**TEST_DEFAULTS, **spec["test"]}
    start, end = case.train_months
    t["start"] = int(t.get("start") or start)
    t["end"] = int(t.get("end") or end)
    t["controls"] = sorted(t.get("controls") or [])
    # net_of is part of the hash only when it names something, so every request made before the
    # field existed keeps its spec_hash and is still recognised as a repeat
    net = sorted(set(t.pop("net_of", None) or []))
    if net:
        t["net_of"] = net
    return {"case_id": spec["case_id"], "variables": sorted(spec["variables"]), "direction": spec["direction"], "test": t}


def spec_hash(canon: dict) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(canon, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def family_for(case: Case, run_id: str, team_id: str) -> FamilyInfo:
    if case.kind == "user":
        rp = case.meta.get("return_panel_id")
        if not rp:
            raise Rejected(["user dataset has no return_panel_id (re-run prepare)"])
        return FamilyInfo(family_id=f"{rp}|{team_id}", kind="research", return_panel_id=rp, team_id=team_id, run_id=None, case_id=None)
    return FamilyInfo(family_id=f"{run_id}|{case.case_id}", kind="eval", return_panel_id=None, team_id=None, run_id=run_id, case_id=case.case_id)


class TestService:
    def __init__(self, settings: Settings, store: CaseStore, log: TestLog):
        self.s, self.store, self.log = settings, store, log
        self.spec_schema = json.loads((settings.schemas_dir / "spec.schema.json").read_text())
        self.result_schema = json.loads((settings.schemas_dir / "result.schema.json").read_text())

    # ---- validation -------------------------------------------------------------------
    def validate(self, spec: dict) -> Case:
        errors: list[str] = []
        try:
            jsonschema.validate(spec, self.spec_schema)
        except jsonschema.ValidationError as e:
            where = "/".join(str(x) for x in e.absolute_path) or "body"
            raise Rejected([f"schema: {where}: {e.message}"]) from None
        case = self.store.get(spec["case_id"])
        if case is None:
            raise Rejected([f"unknown case {spec['case_id']}"])
        unknown = [v for v in spec["variables"] if v not in case.candidates]
        if unknown:
            errors.append(f"not in the case's candidate list: {unknown}")
        t = {**TEST_DEFAULTS, **spec["test"]}
        start, end = case.train_months
        s, e = int(t.get("start") or start), int(t.get("end") or end)
        if s < start or e > end or s > e:
            errors.append(f"months {s}-{e} outside the training months {start}-{end} (reserved months are unavailable to research tests)")
        if not (self.s.min_groups <= int(t["n_groups"]) <= self.s.max_groups):
            errors.append(f"n_groups must be between {self.s.min_groups} and {self.s.max_groups}")
        if t["weighting"] == "value":
            errors.append("value weighting needs a size column, which arrives with CRSP")
        if t.get("controls"):
            # A decile sort has no agreed way to "control" (double sort, residualize, Fama-MacBeth
            # all give different statistics), so controls are not applied at MS2. Accepting them
            # would return the uncontrolled t under a new spec_hash: the same test counted again.
            errors.append("controls must be empty at MS2: they are not applied to the decile sort, so a control "
                          "set would repeat the uncontrolled test under a new count (controlled tests arrive at MS3)")
        net = list(t.get("net_of") or [])
        if net:
            outside = [v for v in net if v not in case.candidates]
            if outside:
                errors.append(f"net_of: not in the case's candidate list: {outside}")
            own = [v for v in net if v in spec["variables"]]
            if own:
                errors.append(f"net_of: a variable cannot be tested net of itself: {own}")
        if errors:
            raise Rejected(errors)
        return case

    # ---- the call ---------------------------------------------------------------------
    def run(self, spec: dict) -> Outcome:
        run_id = spec.get("run_id", "r-unknown")
        case_id = spec.get("case_id", "")
        try:
            case = self.validate(spec)
        except Rejected as rej:
            case = self.store.get(case_id) if case_id else None
            if case is not None:
                self._log_rejected(spec, case, run_id, rej.errors)
            return Outcome(422, {"status": "rejected", "errors": rej.errors, "counted": False})

        fam = family_for(case, run_id, self.s.team_id)
        canon = canonical_spec(spec, case)
        h = spec_hash(canon)
        self.log.ensure_context(fam, case.meta, run_id)

        with self.log.family_lock(fam.family_id):
            if self.log.holdout_looks(fam.family_id):
                errors = ["Research family is closed: reserved data has been opened."]
                self._log_rejected(spec, case, run_id, errors, locked=True)
                return Outcome(422, {"status": "rejected", "code": "family_closed", "errors": errors, "counted": False})
            count = self.log.family_count(fam.family_id)
            test_index = self.log.run_test_index(run_id)
            repeat = self.log.find_repeat(fam.family_id, h)
            if repeat is not None:
                k = max(count, 1)
                body = {**repeat.result, "test_index": test_index, "looks_this_call": 0, "looks_so_far": count,
                        "hurdle": round(bonferroni_hurdle(k, self.s.alpha, self.s.two_sided), 4), "repeat_of": str(repeat.id)}
                for r in body["results"]:
                    r["passes_hurdle"] = bool(r["signed_t"] > body["hurdle"])
                self._insert(fam, case, run_id, test_index, None, h, canon, body, "ok", 0, repeat.id)
                return Outcome(200, body)
            looks = len(canon["variables"])
            if self.log.run_looks(run_id) + looks > self.s.max_looks_per_run:
                msg = f"cap of {self.s.max_looks_per_run} counted looks per run reached"
                self._log_rejected(spec, case, run_id, [msg], locked=True)   # the family lock is already held
                return Outcome(422, {"status": "rejected", "errors": [msg], "counted": False})
            try:
                results = [self._compute(case, v, canon) for v in canon["variables"]]
            except Rejected as rej:
                # a net_of request the data cannot answer (conditional.py); known only once the data is read
                self._log_rejected(spec, case, run_id, rej.errors, locked=True)   # the family lock is already held
                return Outcome(422, {"status": "rejected", "errors": rej.errors, "counted": False})
            # Checked here, not in validate(): the number of usable months depends on the
            # variable's coverage in the window, which is only known once the sort has run.
            # Rejected before the insert, so nothing is counted.
            short = [f"{r['variable']} ({r['n_months']})" for r in results
                     if r["n_months"] < self.s.min_months or r["t_stat"] is None]
            if short:
                msg = (f"fewer than {self.s.min_months} months with a long-short spread, or no variation in the "
                       f"spread, so no t-statistic exists: {', '.join(short)}")
                self._log_rejected(spec, case, run_id, [msg], locked=True)   # the family lock is already held
                return Outcome(422, {"status": "rejected", "errors": [msg], "counted": False})
            seq = count + looks
            hurdle = round(bonferroni_hurdle(seq, self.s.alpha, self.s.two_sided), 4)
            for r in results:
                r["passes_hurdle"] = bool(r["signed_t"] > hurdle)
            body = {"test_index": test_index, "spec_hash": h, "family_id": fam.family_id,
                    "dataset_fingerprint": case.meta["dataset_fingerprint"], "results": results,
                    "looks_this_call": looks, "looks_so_far": seq, "hurdle": hurdle, "repeat_of": None}
            if canon["test"].get("net_of"):
                body["net_of"] = canon["test"]["net_of"]     # what the statistics are net of, for a reader of the log
            jsonschema.validate(body, self.result_schema)
            self._insert(fam, case, run_id, test_index, seq, h, canon, body, "ok", looks, None)
            return Outcome(200, body)

    def _compute(self, case: Case, variable: str, canon: dict) -> dict:
        t = canon["test"]
        df = case.frame()
        m = df["month"].to_numpy()
        mask = (m >= t["start"]) & (m <= t["end"])
        v = df[variable].to_numpy()[mask]
        extra: dict = {}
        if t.get("net_of"):
            net = net_of(m[mask], v, [df[c].to_numpy()[mask] for c in t["net_of"]])
            self._check_net_of(net, variable, t)
            extra["net_of_coverage"] = round(net.coverage, 4)
            if net.median_r2 is not None:
                extra["net_of_r2"] = round(max(0.0, min(1.0, net.median_r2)), 6)
            if net.median_r2 is not None and net.median_r2 > FULLY_EXPLAINED_R2 and net.used_months >= self.s.min_months:
                # nothing of the variable is left; a sort on the rounding error would be noise with a t attached
                return {"variable": variable, "t_stat": 0.0, "signed_t": 0.0, "mean_ls_return": 0.0,
                        "n_months": int(net.used_months), "passes_hurdle": False, **extra, "net_of_note": FULLY_EXPLAINED_NOTE}
            v = net.score
        ls = long_short(m[mask], v, df["ret_next"].to_numpy()[mask], int(t["n_groups"]))
        # t_stat None = undefined (too few months or a constant spread); run() rejects the request
        tstat = float(ls.t) if ls.n_months >= 2 and np.isfinite(ls.t) else None
        signed = None if tstat is None else (tstat if canon["direction"] == "positive" else -tstat)
        return {"variable": variable, "t_stat": tstat, "signed_t": signed, "mean_ls_return": _num(ls.mean),
                "n_months": int(ls.n_months), "passes_hurdle": False, **extra}

    def _check_net_of(self, net, variable: str, t: dict) -> None:
        """Refuse a net_of request whose residual would not mean what it says (conditional.py)."""
        if net.used_months == 0:
            return                      # no month has enough firms: the months rule in run() refuses it
        errors = []
        names = [variable, *t["net_of"]]
        need = max(int(t["n_groups"]), MIN_DISTINCT)
        few = [f"{name} ({k})" for name, k in zip(names, net.median_distinct) if k < need]
        if few:
            errors.append(f"net_of needs at least {need} distinct values per variable in a typical month "
                          f"(the larger of n_groups and {MIN_DISTINCT}); too few: {', '.join(few)}")
        flat = [t["net_of"][i] for i in net.constant_controls]
        if flat:
            errors.append(f"net_of: a control with no variation in at least one month explains nothing there: {', '.join(flat)}")
        if errors:
            raise Rejected(errors)

    def _insert(self, fam, case, run_id, test_index, seq, h, canon, body, status, looks, repeat_of) -> None:
        self.log.insert(TestRow(
            family_id=fam.family_id, team_id=fam.team_id, run_id=run_id, case_id=case.case_id,
            dataset_fingerprint=case.meta["dataset_fingerprint"], return_panel_id=case.meta.get("return_panel_id"),
            test_index=test_index, family_seq=seq, spec_hash=h, spec=canon, result=body, status=status, looks=looks,
            repeat_of=repeat_of, suite_version=case.meta.get("suite_version"), suite_build_id=case.meta.get("suite_build_id"),
            code_commit=self.s.code_commit, interface_version=INTERFACE_VERSION))

    def _log_rejected(self, spec: dict, case: Case, run_id: str, errors: list[str], locked: bool = False) -> None:
        try:
            fam = family_for(case, run_id, self.s.team_id)
        except Rejected:
            fam = FamilyInfo(family_id=f"{run_id}|{case.case_id}", kind="eval", return_panel_id=None, team_id=None, run_id=run_id, case_id=case.case_id)
        self.log.ensure_context(fam, case.meta, run_id)

        def write():
            self._insert(fam, case, run_id, self.log.run_test_index(run_id), None,
                         "sha256:" + hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest(),
                         {k: v for k, v in spec.items() if k != "run_id"} | {"_errors": errors}, None, "rejected", 0, None)

        if locked:
            write()
        else:
            with self.log.family_lock(fam.family_id):
                write()

    def family_status(self, family_id: str) -> dict:
        count = self.log.family_count(family_id)
        return {"family_id": family_id, "looks_so_far": count,
                "hurdle": round(bonferroni_hurdle(max(count, 1), self.s.alpha, self.s.two_sided), 4),
                "holdout_looks_used": self.log.holdout_looks(family_id), "holdout_cap": self.s.holdout_cap,
                "generated": time.time()}


def _num(x: float) -> float:
    return float(x) if np.isfinite(x) else 0.0
