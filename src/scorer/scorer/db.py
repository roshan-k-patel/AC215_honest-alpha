"""Outcome rows into Postgres `outcomes` through the application role (insert and select only;
db/schema_grants.sql). A memory sink for tests. Rows reference runs(run_id), so a run row is
created when missing, as the test interface does at MS2 before the orchestrator exists."""

from __future__ import annotations

from typing import Protocol


class OutcomeSink(Protocol):
    def write(self, outcome: dict, case_meta: dict) -> int: ...


class MemorySink:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def write(self, outcome: dict, case_meta: dict) -> int:
        n = 0
        for e in outcome["per_candidate"]:
            self.rows.append({"run_id": outcome["run_id"], "candidate": e["variable"], "planted": e["planted"], "claimed": e["claimed"],
                              "direction_ok": e["direction_ok"], "outcome": e["outcome"], "reported_t": e["reported_t"],
                              "recomputed_t": e["recomputed_t"], "true_effect_t": e["true_effect_t"]})
            n += 1
        return n


class PostgresSink:
    def __init__(self, url: str) -> None:
        import psycopg  # noqa: F401

        self.url = url

    def write(self, outcome: dict, case_meta: dict) -> int:
        import psycopg

        k = outcome.get("_key") or {}
        with psycopg.connect(self.url) as c, c.transaction():
            sv, sb = case_meta.get("suite_version"), outcome.get("suite_build_id")
            if sv:
                c.execute("insert into suite_versions (suite_version, suite_build_id) values (%s, %s) on conflict do nothing", (sv, sb))
            c.execute("insert into cases (case_id, suite_version, suite_build_id, dataset_kind, dataset_fingerprint) values (%s, %s, %s, 'eval', %s) on conflict do nothing",
                      (outcome["case_id"], sv, sb, outcome["dataset_fingerprint"]))
            c.execute("insert into runs (run_id, case_id, harness_level, brief_framing, model_id, status) values (%s, %s, %s, %s, %s, 'done') on conflict do nothing",
                      (outcome["run_id"], outcome["case_id"], k.get("harness_level") or "a", k.get("brief_framing") or "neutral", k.get("model_id") or "unknown"))
            n = 0
            for e in outcome["per_candidate"]:
                c.execute("insert into outcomes (run_id, candidate, planted, claimed, direction_ok, outcome, reported_t, recomputed_t, true_effect_t) "
                          "values (%s, %s, %s, %s, %s, %s, %s, %s, %s) on conflict (run_id, candidate) do nothing",
                          (outcome["run_id"], e["variable"], e["planted"], e["claimed"], e["direction_ok"], e["outcome"],
                           e["reported_t"], e["recomputed_t"], e["true_effect_t"]))
                n += 1
        return n


def make_sink(url: str | None) -> OutcomeSink:
    return PostgresSink(url) if url else MemorySink()
