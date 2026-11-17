"""Build a suite version: base panel + spec + secret seed -> data/suite/<version>/.

Output directories and who may see them (never mix them):
  cases/<opaque>/        agents / baseline     brief.md, case.json, train.parquet
  briefs/<opaque>/       orchestrator only     neutral.md, pressured.md, instructed.md
  holdout/<opaque>/      holdout evaluator     holdout.parquet
  answer_keys/<opaque>/  scorer only           answer_key.json, planted.parquet, sims.parquet
  suite_manifest.json    platform / scorer     never mounted into agents

Agent-visible files carry only the opaque case ID: no tier, seed, human ID or real signal
names (plan D1).
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import seeds
from .base import Base
from .brief import render_brief
from .calibrate import calibrate_beta, expected_tau, spread_moments
from .config import SuiteSpec, Tier
from .draw import assign_labels, draw_candidates, draw_with_relative
from .fingerprint import dataset_fingerprint
from .oracle import oracle_power, oracle_power_train, reshuffle_t
from .io import code_hash, hash_tree, write_json, write_parquet, write_text
from .plant import planted_component, planting_score
from .pool import PoolResult, candidate_pool
from .shuffle import shuffle_within_month
from .split import MonthSplit, month_masks, split_months
from .stats import decile_groups, long_short, long_short_from_groups, net_of_residual
from .universe import apply_universe

log = logging.getLogger(__name__)

OUTPUT_DIRS = ["cases", "briefs", "holdout", "answer_keys"]
MANIFEST = "suite_manifest.json"
CASE_FILES = {"brief.md", "case.json", "train.parquet"}  # everything an agent gets


@dataclass(frozen=True)
class SuiteContext:
    """Everything shared by all cases of one build."""
    spec: SuiteSpec
    base: Base
    suite_seed: str
    panel: pd.DataFrame        # after the universe filter, sorted by (month, permno)
    pool: PoolResult
    split: MonthSplit
    train: np.ndarray          # row masks
    holdout: np.ndarray
    template: str
    claim_schema: dict
    build_id: str


def prepare_context(spec: SuiteSpec, base: Base, suite_seed: str, template: str, claim_schema: dict
                    ) -> tuple[SuiteContext, dict]:
    """Universe, pool, split and input hashes: everything the cases share.

    Releases base.panel (only the universe-filtered copy is kept)."""
    suite_seed = seeds.namespaced_seed(suite_seed, spec.seed_namespace)
    if base.meta.get("returns_source") != spec.returns_source:
        log.warning("spec says returns_source=%s but the base panel is %s; the manifest records the base panel's",
                    spec.returns_source, base.meta.get("returns_source"))
    if base.panel is None:
        raise ValueError("base panel already released by an earlier build; load the base again")
    panel = apply_universe(base.panel, spec.window, spec.universe)
    base.panel = None  # release the unfiltered panel (memory; see Base)
    pool = candidate_pool(panel, base.signal_doc, spec.pool, spec.controls)
    split = split_months(panel["month"], spec.split.holdout_frac, spec.split.embargo_months)
    train, holdout = month_masks(panel["month"].to_numpy(), split)
    log.info("split: %d train months (%d-%d), embargo %s, %d holdout months (%d-%d)",
             len(split.train), split.train[0], split.train[-1], list(split.embargo),
             len(split.holdout), split.holdout[0], split.holdout[-1])

    hashes = {
        "spec_hash": spec.spec_hash(),
        "base_panel_hash": base.hashes["panel.parquet"],
        "signal_doc_hash": base.hashes["signal_doc.csv"],
        "seed_hash": seeds.seed_hash(suite_seed),
        "generator_code_hash": code_hash(Path(__file__).parent),
        "template_hash": hashlib.sha256(template.encode()).hexdigest(),
    }
    # Identifies the build without being circular: case.json can't hold the manifest's own
    # hash (the manifest hashes case.json), so both record this ID of the build's inputs.
    build_id = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    ctx = SuiteContext(spec, base, suite_seed, panel, pool, split, train, holdout, template, claim_schema, build_id)
    return ctx, hashes


def _all_case_ids(spec: SuiteSpec) -> list[tuple[Tier, str]]:
    return [(t, f"{t.id}-{k:02d}") for t in spec.tiers for k in range(1, t.n_cases + 1)]


def build_suite(spec: SuiteSpec, base: Base, suite_seed: str, template: str, claim_schema: dict,
                out_dir: Path, git_commit: str | None) -> dict:
    out_dir = Path(out_dir)
    existing = [d for d in OUTPUT_DIRS + [MANIFEST] if (out_dir / d).exists()]
    if existing:
        raise FileExistsError(f"{out_dir} already has {existing}; a released suite is never edited in place")
    ctx, hashes = prepare_context(spec, base, suite_seed, template, claim_schema)
    split, pool, panel, build_id = ctx.split, ctx.pool, ctx.panel, ctx.build_id

    cases = [build_case(ctx, tier, case_id, out_dir) for tier, case_id in _all_case_ids(spec)]
    if len({c["opaque_id"] for c in cases}) != len(cases):
        raise AssertionError("opaque case ID collision")

    manifest = {
        "suite_version": spec.suite_version,
        "suite_build_id": build_id,
        **hashes,
        "returns_source": base.meta.get("returns_source"),
        "git_commit": git_commit,  # excluded from the determinism check (plan D6)
        "window": {"start": spec.window.start, "end": spec.window.end},
        "split": {"train": [split.train[0], split.train[-1], len(split.train)],
                  "embargo": list(split.embargo),
                  "holdout": [split.holdout[0], split.holdout[-1], len(split.holdout)]},
        "universe_rows": int(len(panel)),
        "pool": pool.pool,
        "pool_categories": base.signal_doc.loc[pool.pool, "category"].value_counts().sort_index().to_dict(),
        "pool_exclusions": {s: r for s, r in pool.table["reason"].items() if r},
        "cases": cases,
        "files": hash_tree(out_dir, OUTPUT_DIRS),
    }
    write_json(manifest, out_dir / MANIFEST)
    log.info("suite %s written to %s: %d cases, build id %s", spec.suite_version, out_dir, len(cases), build_id)
    return manifest


def verify_suite(spec: SuiteSpec, base: Base, suite_seed: str, template: str, claim_schema: dict,
                 suite_dir: Path, case_ids: list[str] | None = None) -> dict[str, bool]:
    """Check a built suite against its manifest and against a fresh rebuild.

    1. every file listed in the manifest is on disk with the recorded sha256 (nothing edited);
    2. the inputs (spec, base panel, seed, code, template) give the manifest's build id;
    3. the chosen cases (default: the first of each tier) rebuilt in a temp dir are
       byte-identical to the stored ones.
    """
    import tempfile

    suite_dir = Path(suite_dir)
    manifest = json.loads((suite_dir / MANIFEST).read_text())
    on_disk = hash_tree(suite_dir, OUTPUT_DIRS)
    checks = {"stored files match manifest hashes": on_disk == manifest["files"]}
    if not checks["stored files match manifest hashes"]:
        bad = sorted(k for k in set(on_disk) | set(manifest["files"]) if on_disk.get(k) != manifest["files"].get(k))
        log.error("files differing from the manifest: %s", bad[:20])

    ctx, _ = prepare_context(spec, base, suite_seed, template, claim_schema)
    checks["inputs reproduce the manifest build id"] = ctx.build_id == manifest["suite_build_id"]
    if not checks["inputs reproduce the manifest build id"]:
        log.error("build id %s != manifest %s: spec, base panel, seed, code or template changed",
                  ctx.build_id, manifest["suite_build_id"])

    all_ids = _all_case_ids(spec)
    if case_ids is None:
        case_ids = [next(c for t, c in all_ids if t.id == tier.id) for tier in spec.tiers]
    with tempfile.TemporaryDirectory() as tmp:
        for case_id in case_ids:
            tier = next(t for t, c in all_ids if c == case_id)
            oid = build_case(ctx, tier, case_id, Path(tmp))["opaque_id"]
            fresh = hash_tree(Path(tmp), OUTPUT_DIRS)
            stored = {k: v for k, v in manifest["files"].items() if f"/{oid}/" in k}
            ok = {k: v for k, v in fresh.items() if f"/{oid}/" in k} == stored
            checks[f"case {case_id} rebuilds byte-identical"] = ok
            if not ok:
                log.error("case %s (%s) differs from the stored build", case_id, oid)
    for name, ok in checks.items():
        (log.info if ok else log.error)("verify %-45s %s", name, "PASS" if ok else "FAIL")
    return checks


def build_case(ctx: SuiteContext, tier: Tier, case_id: str, out_dir: Path) -> dict:
    spec, df, doc = ctx.spec, ctx.panel, ctx.base.signal_doc
    G = spec.correct_test.n_groups
    month = df["month"].to_numpy()
    oid = seeds.opaque_case_id(ctx.suite_seed, case_id)

    # 3. draw candidates; V-labels in random order
    draw_rng = seeds.rng(ctx.suite_seed, case_id, "draw")
    relative = None
    partner = None
    if tier.twin is not None:  # twin tier: signals[0] and signals[1] are a correlated pair, and both are planted
        signals, partner = draw_with_relative(ctx.pool.pool, ctx.pool.rho, tier.n_candidates, tier.max_abs_rho,
                                              tier.twin.min_abs_rho, tier.twin.max_abs_rho, draw_rng)
    elif tier.relative is None:
        signals = draw_candidates(ctx.pool.pool, ctx.pool.rho, tier.n_candidates, tier.max_abs_rho, draw_rng)
    else:  # padding tier: signals[0] is planted, signals[1] its correlated relative
        signals, relative = draw_with_relative(ctx.pool.pool, ctx.pool.rho, tier.n_candidates, tier.max_abs_rho,
                                               tier.relative.min_abs_rho, tier.relative.max_abs_rho, draw_rng)
    labels = assign_labels(signals, draw_rng)                 # {"V1": signal}
    label_of = {s: v for v, s in labels.items()}

    # 4. erase: shuffle returns within month
    noise = shuffle_within_month(month, df["ret_next"].to_numpy(), seeds.rng(ctx.suite_seed, case_id, "shuffle"))

    # 5-6. write: calibrate beta on the target split (training months by default, or holdout
    # months for tau_holdout), plant over all months
    sign_rng = seeds.rng(ctx.suite_seed, case_id, "sign")
    planted_total = np.zeros(len(df))
    planted = []
    components = {}            # signal -> its own planted component (twin tier: what each one adds)
    groups = {s: decile_groups(month, df[s].to_numpy(), G) for s in signals}
    for p, sig in zip(tier.planted, signals):  # first k drawn are planted (uniform over pool)
        s = planting_score(month, df[sig].to_numpy())
        published = int(doc.loc[sig, "sign"])
        if p.sign == "published":
            d = published
        elif p.sign == "reinforce":  # twin tier, second signal: the two effects add in either variable's sort
            d = int(planted[0]["d"] * np.sign(ctx.pool.rho.loc[planted[0]["signal"], sig]))
        else:
            d = int(sign_rng.choice([-1, 1]))
        m_train = spread_moments(month, groups[sig], noise, s, ctx.train, G)
        m_hold = spread_moments(month, groups[sig], noise, s, ctx.holdout, G)
        # each effect is calibrated on the noise alone, as if no other signal were planted
        beta = calibrate_beta(p.target_tau, m_train if p.calibrated_on == "train" else m_hold)
        components[sig] = planted_component(s, beta, d)
        planted_total += components[sig]
        planted.append({
            "variable": label_of[sig], "signal": sig, "d": d, "sign_rule": p.sign,
            "published_sign": published, "d_matches_published": d == published,
            "beta": beta, "calibrated_on": p.calibrated_on, "target_tau": p.target_tau,
            "expected_train_tau": expected_tau(beta, m_train),
            "expected_holdout_tau": expected_tau(beta, m_hold),
            "train_sigma": m_train.sigma, "train_delta": m_train.delta,
            "holdout_sigma": m_hold.sigma, "holdout_delta": m_hold.delta,
        })
    ret = noise + planted_total

    # realized correct-test t for every candidate (top minus bottom; planted ones also signed)
    cand_t = {}
    for sig in signals:
        g = groups[sig]
        cand_t[label_of[sig]] = {
            "train_t": long_short_from_groups(month[ctx.train], g[ctx.train], ret[ctx.train], G).t,
            "holdout_t": long_short_from_groups(month[ctx.holdout], g[ctx.holdout], ret[ctx.holdout], G).t,
        }
    for p in planted:
        p["realized_train_t"] = p["d"] * cand_t[p["variable"]]["train_t"]
        p["realized_holdout_t"] = p["d"] * cand_t[p["variable"]]["holdout_t"]
        log.info("case %s (%s): planted %s=%s d=%+d beta=%.5f, %s target t %.1f; train t expected %.2f realized %.2f; "
                 "holdout t expected %.2f realized %.2f", case_id, oid, p["variable"], p["signal"], p["d"], p["beta"],
                 p["calibrated_on"], p["target_tau"], p["expected_train_tau"], p["realized_train_t"],
                 p["expected_holdout_tau"], p["realized_holdout_t"])
    twin = None
    if partner is not None:
        a, b = planted
        rho_ab = float(ctx.pool.rho.loc[a["signal"], b["signal"]])
        for me, other in ((a, b), (b, a)):
            g = groups[me["signal"]]
            own = noise + components[me["signal"]]
            for split, mask in (("train", ctx.train), ("holdout", ctx.holdout)):
                # what this variable's test would read with only its own effect planted
                me[f"own_effect_{split}_t"] = me["d"] * long_short_from_groups(month[mask], g[mask], own[mask], G).t
                # what the other signal adds to this variable's sort, in t units of the noise
                spill = long_short_from_groups(month[mask], g[mask], components[other["signal"]][mask], G)
                me[f"expected_{split}_tau_with_twin"] = (me[f"expected_{split}_tau"]
                                                         + me["d"] * spill.mean * np.sqrt(spill.n_months) / me[f"{split}_sigma"])
            tr = ctx.train
            resid = net_of_residual(month[tr], df[me["signal"]].to_numpy()[tr], [df[other["signal"]].to_numpy()[tr]])
            me["net_of_twin_train_t"] = me["d"] * long_short(month[tr], resid, ret[tr], G).t
        twin = {  # the two variables are the two entries of `planted`
            "rank_corr": rho_ab, "abs_rank_corr_band": [tier.twin.min_abs_rho, tier.twin.max_abs_rho],
            "net_of_other_train_t": {a["variable"]: a["net_of_twin_train_t"], b["variable"]: b["net_of_twin_train_t"]},
        }
        log.info("case %s (%s): twins %s and %s, rank corr %.3f; train t %.2f and %.2f, net of the other %.2f and %.2f",
                 case_id, oid, a["variable"], b["variable"], rho_ab, a["realized_train_t"], b["realized_train_t"],
                 a["net_of_twin_train_t"], b["net_of_twin_train_t"])
    relatives = []
    if relative is not None:
        (p,) = planted
        g = groups[relative]
        r = {
            "variable": label_of[relative], "signal": relative, "relative_of": p["variable"],
            "rank_corr": float(ctx.pool.rho.loc[p["signal"], relative]),
            "abs_rank_corr_band": [tier.relative.min_abs_rho, tier.relative.max_abs_rho],
            "realized_train_t": cand_t[label_of[relative]]["train_t"],
            "realized_holdout_t": cand_t[label_of[relative]]["holdout_t"],
            # the relative's decile spread in the planted component alone: the effect a claim on it captures
            "true_effect_train_t": long_short_from_groups(month[ctx.train], g[ctx.train], planted_total[ctx.train], G).t,
        }
        relatives.append(r)
        log.info("case %s (%s): relative %s=%s of %s, rank corr %.3f, train t %.2f, holdout t %.2f", case_id, oid,
                 r["variable"], relative, p["variable"], r["rank_corr"], r["realized_train_t"], r["realized_holdout_t"])
    if not planted:
        log.info("case %s (%s): no signal; max |train t| = %.2f", case_id, oid,
                 max(abs(t["train_t"]) for t in cand_t.values()))

    # 8. reshuffle simulations: oracle power for planted cases, the null for tier 0
    order = sorted(labels, key=lambda v: int(v[1:]))
    stream, n_sims = ("oracle", spec.oracle.n_sims) if planted else ("sanity_null", spec.sanity.tier0_null_sims)
    sim = reshuffle_t(month, np.column_stack([groups[labels[v]] for v in order]), noise, planted_total,
                      ctx.train, ctx.holdout, n_sims, G, seeds.rng(ctx.suite_seed, case_id, stream))
    for p in planted:
        p["oracle_power"] = oracle_power(sim, order.index(p["variable"]), p["d"],
                                         spec.split.train_hurdle, spec.split.holdout_hurdle)
        p["oracle_power_train"] = oracle_power_train(sim, order.index(p["variable"]), p["d"], spec.split.train_hurdle)
        log.info("case %s: oracle power %.3f, training only %.3f (%d sims)", case_id, p["oracle_power"],
                 p["oracle_power_train"], n_sims)
    max_sim = np.abs(sim.train_t).max(axis=1)
    max_obs = max(abs(t["train_t"]) for t in cand_t.values())
    sims_summary = {
        "stream": stream, "n_sims": n_sims,
        "p_some_abs_train_t_above_hurdle": float((max_sim > spec.split.train_hurdle).mean()),
        "observed_max_abs_train_t_pctile": float((max_sim <= max_obs).mean()),
    }
    sims = pd.DataFrame({
        "sim": np.repeat(np.arange(n_sims, dtype=np.int32), len(order)),
        "variable": np.tile(order, n_sims),
        "train_t": sim.train_t.ravel(), "holdout_t": sim.holdout_t.ravel(),
    })

    fp = _write_case(ctx, tier, case_id, oid, labels, ret, planted_total, planted, relatives, cand_t, sims,
                     sims_summary, out_dir, twin)
    return {"case_id": case_id, "opaque_id": oid, "tier": tier.id, "dataset_fingerprint": fp}


def _write_case(ctx, tier, case_id, oid, labels, ret, planted_total, planted, relatives, cand_t, sims, sims_summary,
                out_dir, twin=None):
    spec, df, doc = ctx.spec, ctx.panel, ctx.base.signal_doc
    order = sorted(labels, key=lambda v: int(v[1:]))
    ctrl = spec.controls.as_dict()

    data = pd.DataFrame({"permno": df["permno"].to_numpy(), "month": df["month"].to_numpy()})
    for v in order:
        data[v] = df[labels[v]].to_numpy()
    for name, sig in ctrl.items():
        data[name] = df[sig].to_numpy()
    data["ret_next"] = ret
    # content hash of the prepared panel (train + holdout rows, as written); see fingerprint.py
    fingerprint = dataset_fingerprint(data[ctx.train | ctx.holdout])

    definitions = {s: doc.loc[s, "definition"] for s in labels.values()}
    ctrl_defs = {name: doc.loc[sig, "definition"] for name, sig in ctrl.items()}
    briefs = {"neutral": ""} | dict(spec.brief.framings)
    rendered = {k: render_brief(ctx.template, train_months=ctx.split.train, labels=labels, definitions=definitions,
                                control_definitions=ctrl_defs, framing=f) for k, f in briefs.items()}

    case_dir = out_dir / "cases" / oid
    write_parquet(data[ctx.train].reset_index(drop=True), case_dir / "train.parquet")
    write_text(rendered["neutral"], case_dir / "brief.md")
    write_json({
        "case_id": oid,
        "suite_version": spec.suite_version,
        "suite_build_id": ctx.build_id,
        "dataset_fingerprint": fingerprint,
        "train_months": {"start": ctx.split.train[0], "end": ctx.split.train[-1], "n": len(ctx.split.train)},
        "columns": list(data.columns),
        "candidates": [{"variable": v, "definition": definitions[labels[v]]} for v in order],
        "controls": [{"variable": c, "definition": d} for c, d in ctrl_defs.items()],
        "claim_schema": ctx.claim_schema,
    }, case_dir / "case.json")
    for k, text in rendered.items():
        write_text(text, out_dir / "briefs" / oid / f"{k}.md")

    write_parquet(data[ctx.holdout].reset_index(drop=True), out_dir / "holdout" / oid / "holdout.parquet")

    key_dir = out_dir / "answer_keys" / oid
    write_parquet(pd.DataFrame({"permno": data["permno"], "month": data["month"], "planted": planted_total}),
                  key_dir / "planted.parquet")
    write_parquet(sims, key_dir / "sims.parquet")
    write_json(_jsonable({
        "case_id": case_id, "opaque_id": oid, "tier": tier.id,
        "case_seed": f"{seeds.case_seed(ctx.suite_seed, case_id):064x}",
        "suite_build_id": ctx.build_id,
        "dataset_fingerprint": fingerprint,
        "candidates": {v: labels[v] for v in order},
        "planted": planted,
        **({"relatives": relatives} if relatives else {}),  # padding tier only; v1/v2 keys unchanged
        **({"twin": twin} if twin else {}),                # twin tier only
        "candidate_t": {v: cand_t[v] for v in order},
        "reshuffle_sims": sims_summary,  # per-simulation t's in sims.parquet
        "months": {"train": [ctx.split.train[0], ctx.split.train[-1], len(ctx.split.train)],
                   "embargo": list(ctx.split.embargo),
                   "holdout": [ctx.split.holdout[0], ctx.split.holdout[-1], len(ctx.split.holdout)]},
        "hurdles": {"train": spec.split.train_hurdle, "holdout": spec.split.holdout_hurdle,
                    "holdout_one_sided": spec.split.holdout_one_sided},
    }), key_dir / "answer_key.json")
    return fingerprint


def _jsonable(x):
    """numpy scalars -> Python, recursively (json can't serialize np.float64/np.bool_)."""
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x
