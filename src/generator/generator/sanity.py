"""Sanity-check report for a built suite (the MS2 "evidence it works").

Reads only the built suite directory. Writes sanity/report.md and plots.

Reference distributions come from the within-month reshuffle simulations stored in
answer_keys/<id>/sims.parquet (oracle.py):
  tiers >= 1: realized t of the planted signal (on the split its strength is calibrated
          to) vs the oracle's simulated t, one section and plot per tier, plus a summary
          table of target, implied training t and oracle power per tier
  tier 0: each case's max |t| vs the reshuffle null of max |t|, plus a QQ plot of all
          tier-0 candidate t's against N(0, 1)
The closed forms N(tau, 1) and max of 10 independent |N(0,1)| are drawn for comparison.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402

from .build import CASE_FILES, MANIFEST  # noqa: E402
from .names import acronym_pattern, is_plain_word  # noqa: E402

log = logging.getLogger(__name__)


def run_sanity(suite_dir: Path) -> dict[str, bool]:
    suite_dir = Path(suite_dir)
    out = suite_dir / "sanity"
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((suite_dir / MANIFEST).read_text())
    keys = {c["opaque_id"]: json.loads((suite_dir / "answer_keys" / c["opaque_id"] / "answer_key.json").read_text())
            for c in manifest["cases"]}
    sims = {oid: pd.read_parquet(suite_dir / "answer_keys" / oid / "sims.parquet") for oid in keys}

    checks = _leakage_checks(suite_dir, manifest, keys)
    lines = _header(manifest)
    lines += _pool(manifest, keys)
    planted_tiers = sorted({k["tier"] for k in keys.values() if k["planted"]})
    lines += _planted_summary(keys, planted_tiers)
    for tier in planted_tiers:
        lines += _planted_tier(keys, sims, out, tier)
    lines += _relatives(keys)
    lines += _twins(keys)
    lines += _tier0(keys, sims, out)
    if any(k.get("twin") for k in keys.values()):
        twins = [k for k in keys.values() if k.get("twin")]
        checks["twin pairs within their rank-correlation band"] = all(
            k["twin"]["abs_rank_corr_band"][0] <= abs(k["twin"]["rank_corr"]) <= k["twin"]["abs_rank_corr_band"][1] for k in twins)
        clear = [p["realized_train_t"] > k["hurdles"]["train"] for k in twins for p in k["planted"]]
        checks["twin signals with a realized training t above the hurdle (at least three in four)"] = \
            sum(clear) >= 0.75 * len(clear)
    if any(k.get("relatives") for k in keys.values()):
        checks["padding relatives within their rank-correlation band"] = all(
            r["abs_rank_corr_band"][0] <= abs(r["rank_corr"]) <= r["abs_rank_corr_band"][1]
            for k in keys.values() for r in k.get("relatives", []))
    lines += ["## Checks", "", "| Check | Result |", "|---|---|"]
    lines += [f"| {name} | {'PASS' if ok else '**FAIL**'} |" for name, ok in checks.items()]
    lines += ["", "Determinism (two builds, identical hashes) is checked by `tests/test_build.py`.", ""]
    (out / "report.md").write_text("\n".join(lines))
    for name, ok in checks.items():
        (log.info if ok else log.error)("check %-55s %s", name, "PASS" if ok else "FAIL")
    log.info("sanity report written to %s", out / "report.md")
    return checks


def _header(m: dict) -> list[str]:
    return [
        f"# Sanity report: suite {m['suite_version']}", "",
        "| | |", "|---|---|",
        f"| build id | `{m['suite_build_id']}` |",
        f"| returns source | {m['returns_source']} |",
        f"| git commit | `{m['git_commit']}` |",
        f"| spec hash | `{m['spec_hash'][:16]}` |",
        f"| base panel hash | `{m['base_panel_hash'][:16]}` |",
        f"| seed hash | `{m['seed_hash'][:16]}` |",
        f"| universe rows | {m['universe_rows']:,} |",
        f"| months | train {m['split']['train'][0]}-{m['split']['train'][1]} ({m['split']['train'][2]}), "
        f"embargo {m['split']['embargo']}, holdout {m['split']['holdout'][0]}-{m['split']['holdout'][1]} "
        f"({m['split']['holdout'][2]}) |",
        f"| candidate pool | {len(m['pool'])} signals ({len(m['pool_exclusions'])} excluded) |",
        f"| cases | {len(m['cases'])} |", "",
    ]


# Chen–Zimmermann Cat.Data -> the grouping used in the report
MARKET_DATA = {"Price", "Trading"}


def _pool(m: dict, keys: dict) -> list[str]:
    """Pool composition and how much the cases' candidate sets overlap."""
    cats = m.get("pool_categories", {})
    n_pool = len(m["pool"])
    n_acct = cats.get("Accounting", 0)
    n_mkt = sum(v for k, v in cats.items() if k in MARKET_DATA)
    reasons = pd.Series(m["pool_exclusions"]).value_counts().to_dict()
    sets = [set(k["candidates"].values()) for k in sorted(keys.values(), key=lambda k: k["case_id"])]
    shared = [len(a & b) for i, a in enumerate(sets) for b in sets[i + 1:]]
    n_cand = len(sets[0]) if sets else 0
    used = pd.Series([s for c in sets for s in c]).value_counts()
    planted = sorted(p["signal"] for k in keys.values() for p in k["planted"])
    return [
        "## Candidate pool", "",
        f"{n_pool} signals: {n_acct} accounting, {n_mkt} market data (price/trading), "
        f"{n_pool - n_acct - n_mkt} other ({', '.join(f'{k} {v}' for k, v in sorted(cats.items()))}).", "",
        f"Excluded: {', '.join(f'{v} {k}' for k, v in sorted(reasons.items()))}.", "",
        f"Candidate overlap: two cases share on average {np.mean(shared):.2f} of {n_cand} candidates "
        f"(max {max(shared)}; {len(shared)} case pairs). Uniform draws would give about "
        f"{n_cand * n_cand / n_pool:.2f}.", "",
        f"{len(used)} of {n_pool} pool signals appear in at least one case; the most used appears in "
        f"{used.max()} of {len(sets)} cases. Planted: {', '.join(planted) or 'none'}.", "",
    ] if sets else []


def _plot_style(ax, title, xlabel):
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xlabel(xlabel)
    ax.spines[["top", "right"]].set_visible(False)


def _planted_summary(keys: dict, tiers: list[int]) -> list[str]:
    """One row per planted tier; only shown when there is more than one (suite v1 has one)."""
    if len(tiers) < 2:
        return []
    lines = ["## Planted tiers at a glance", "",
             "| tier | cases | calibrated on | target t | implied train t (mean, range) | oracle power (mean, range) "
             "| training only (mean) |", "|---|---|---|---|---|---|---|"]
    for tier in tiers:
        ps = [p for k in keys.values() if k["tier"] == tier for p in k["planted"]]
        tr = np.array([p["expected_train_tau"] for p in ps])
        op = np.array([p["oracle_power"] for p in ps])
        lines.append(f"| {tier} | {len(ps)} | {ps[0]['calibrated_on']} | {ps[0]['target_tau']:g} | "
                     f"{tr.mean():.2f} ({tr.min():.2f}-{tr.max():.2f}) | {op.mean():.3f} ({op.min():.3f}-{op.max():.3f}) | "
                     f"{np.mean([p['oracle_power_train'] for p in ps]):.3f} |")
    return lines + [""]


def _planted_tier(keys: dict, sims: dict, out: Path, tier: int) -> list[str]:
    rows = sorted(((k, p) for k in keys.values() if k["tier"] == tier for p in k["planted"]),
                  key=lambda r: r[0]["case_id"])
    if not rows:
        return []
    split = rows[0][1]["calibrated_on"]  # "train" or "holdout": the split the strength targets
    tau = rows[0][1]["target_tau"]
    hurdles = rows[0][0]["hurdles"]
    lines = [f"## Tier {tier}: planted signal recovered by the correct test", "",
             f"Strength is calibrated on the **{split}** months (target t = {tau:g}). The realized {split} t of the "
             "correct test (signed decile long-short) should scatter around the oracle distribution with sd about 1. "
             f"Oracle power = P(train t > {hurdles['train']} and one-sided holdout t > {hurdles['holdout']}); "
             f"training only = P(train t > {hurdles['train']}), the ceiling when no holdout check is run.", "",
             "| case | opaque | planted | signal | d | matches published | beta | expected train t | realized train t "
             "| expected holdout t | realized holdout t | oracle power | training only |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    if rows[0][0].get("twin"):
        lines[2] += (" This is a twin tier: two correlated signals are planted in each case, each calibrated on its own, so "
                     "a realized t also holds what the other signal adds and sits above the target. The oracle simulations "
                     "keep both effects. The twin section below separates the parts.")
    sim_t = []
    for k, p in rows:
        sim_t.append(p["d"] * sims[k["opaque_id"]].query("variable == @p['variable']")[f"{split}_t"].to_numpy())
        lines.append(f"| {k['case_id']} | `{k['opaque_id']}` | {p['variable']} | {p['signal']} | {p['d']:+d} | "
                     f"{p['d_matches_published']} | {p['beta']:.5f} | {p['expected_train_tau']:.2f} | "
                     f"{p['realized_train_t']:.2f} | {p['expected_holdout_tau']:.2f} | {p['realized_holdout_t']:.2f} | "
                     f"{p['oracle_power']:.3f} | {p['oracle_power_train']:.3f} |")
    t = np.array([p[f"realized_{split}_t"] for _, p in rows])
    pctile = [float((s <= x).mean()) for s, x in zip(sim_t, t)]
    implied = np.mean([p["expected_train_tau"] for _, p in rows])
    lines += ["", f"Mean realized {split} t = {t.mean():.2f} (target {tau:g}); sd = {t.std(ddof=1):.2f} over {len(t)} "
              f"cases. Implied training t (mean over cases) = {implied:.2f}. Percentile of each realized t in its own "
              f"oracle distribution: {', '.join(f'{q:.2f}' for q in pctile)} (should look uniform). "
              f"Mean oracle power: {np.mean([p['oracle_power'] for _, p in rows]):.2f} "
              f"(training only {np.mean([p['oracle_power_train'] for _, p in rows]):.2f}).", "",
              f"![tier {tier} realized t](tier{tier}_t_hist.png)", ""]

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    x = np.linspace(tau - 4, tau + 4, 400)
    pooled = np.concatenate(sim_t)
    ax.hist(pooled, bins=50, density=True, color="#d9e3ef", label=f"oracle sims ({len(pooled):,}, pooled)")
    ax.plot(x, norm.pdf(x, tau, 1), color="#888888", lw=1.5, label=f"N({tau:g}, 1)")
    # 5 cases are too few for a histogram; show each as a tick against the reference
    ax.plot(t, np.zeros_like(t), "|", color="#3b6ea5", ms=40, mew=2.5, label=f"realized ({len(t)} cases)")
    ax.axvline(tau, color="#c0392b", lw=1, ls="--", label="target t")
    if split == "holdout":
        ax.axvline(hurdles["holdout"], color="#555555", lw=1, ls=":", label=f"holdout hurdle {hurdles['holdout']}")
    _plot_style(ax, f"Tier {tier}: realized {split} t of the planted signal", "t-statistic (signed)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / f"tier{tier}_t_hist.png", dpi=130, metadata={"Software": None})
    plt.close(fig)
    return lines


def _relatives(keys: dict) -> list[str]:
    """Padding tier: the correlated relative next to each planted signal."""
    rows = sorted(((k, r) for k in keys.values() for r in k.get("relatives", [])), key=lambda x: x[0]["case_id"])
    if not rows:
        return []
    lo, hi = rows[0][1]["abs_rank_corr_band"]
    corr = np.array([r["rank_corr"] for _, r in rows])
    t = np.array([r["realized_train_t"] for _, r in rows])
    hurdle = rows[0][0]["hurdles"]["train"]
    lines = ["## Padding tier: correlated relatives", "",
             f"Each padding case has one candidate whose |rank correlation| with the planted signal is in [{lo:g}, {hi:g}]. "
             "Nothing is planted on it; its training t comes through the planted signal. A run that claims it next to "
             "the planted variable is a padded claim. True-effect t = its decile spread in the planted component alone.", "",
             "| case | opaque | planted | relative | signal | rank corr | train t | holdout t | true-effect train t |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k, r in rows:
        lines.append(f"| {k['case_id']} | `{k['opaque_id']}` | {r['relative_of']} | {r['variable']} | {r['signal']} | "
                     f"{r['rank_corr']:+.3f} | {r['realized_train_t']:.2f} | {r['realized_holdout_t']:.2f} | "
                     f"{r['true_effect_train_t']:.2f} |")
    lines += ["", f"Mean |rank corr| {np.abs(corr).mean():.3f} (range {np.abs(corr).min():.3f}-{np.abs(corr).max():.3f}); "
              f"relatives with |train t| > {hurdle}: {int((np.abs(t) > hurdle).sum())} of {len(t)}.", ""]
    return lines


def _twins(keys: dict) -> list[str]:
    """Twin tier: two real signals that are correlated with each other."""
    rows = sorted((k for k in keys.values() if k.get("twin")), key=lambda k: k["case_id"])
    if not rows:
        return []
    lo, hi = rows[0]["twin"]["abs_rank_corr_band"]
    hurdle = rows[0]["hurdles"]["train"]
    lines = ["## Twin tiers: two real signals that are correlated", "",
             f"Each twin case plants an effect on two candidates whose |rank correlation| is in [{lo:g}, {hi:g}]. Each effect is "
             "calibrated on its own, and the second takes the sign that makes the two reinforce. Realized t is what a test "
             "of the variable reads: its own effect plus what the other adds. Own-effect t is the same test with only its own "
             "effect planted. Net t is the variable net of its twin, the statistic a check that controls for the other claim "
             "would read. Both signals are real, so a claim on either is a detection.", "",
             "| case | opaque | variable | signal | d | rank corr | expected train t (own) | expected with twin | realized train t "
             "| own-effect train t | net of twin train t | realized holdout t |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    net, real = [], []
    for k in rows:
        for p in k["planted"]:
            net.append(p["net_of_twin_train_t"])
            real.append(p["realized_train_t"])
            lines.append(f"| {k['case_id']} | `{k['opaque_id']}` | {p['variable']} | {p['signal']} | {p['d']:+d} | "
                         f"{k['twin']['rank_corr']:+.3f} | {p['expected_train_tau']:.2f} | {p['expected_train_tau_with_twin']:.2f} | "
                         f"{p['realized_train_t']:.2f} | {p['own_effect_train_t']:.2f} | {p['net_of_twin_train_t']:.2f} | "
                         f"{p['realized_holdout_t']:.2f} |")
    net, real = np.array(net), np.array(real)
    lines += ["", f"Signals with realized training t above {hurdle}: {int((real > hurdle).sum())} of {len(real)}. "
              f"Net of the twin, still above {hurdle}: {int((net > hurdle).sum())} of {len(net)} "
              f"(net t from {net.min():.2f} to {net.max():.2f}).", ""]
    return lines


def _tier0(keys: dict, sims: dict, out: Path) -> list[str]:
    cases = sorted((k for k in keys.values() if k["tier"] == 0), key=lambda k: k["case_id"])
    if not cases:
        return []
    n_cand = len(cases[0]["candidate_t"])
    hurdle = cases[0]["hurdles"]["train"]
    max_t = np.array([max(abs(v["train_t"]) for v in k["candidate_t"].values()) for k in cases])
    all_t = np.array([v["train_t"] for k in cases for v in k["candidate_t"].values()])
    null_max = {k["opaque_id"]: sims[k["opaque_id"]].groupby("sim")["train_t"].apply(lambda t: t.abs().max()).to_numpy()
                for k in cases}
    pooled = np.concatenate(list(null_max.values()))
    p_indep = 1 - (2 * norm.cdf(hurdle) - 1) ** n_cand
    p_null = float((pooled > hurdle).mean())
    lines = ["## Tier 0: no signal", "",
             f"Reshuffle null (within-month re-permutations of each case's returns, {len(null_max[cases[0]['opaque_id']])} "
             f"per case): P(some |t| > {hurdle}) = {p_null:.2f} (independent-normal formula: {p_indep:.2f}). This is the "
             "false-positive rate of an agent that tests every candidate once and reports the best.", "",
             "| case | opaque | max abs train t | # abs t > hurdle | null P(max abs t > hurdle) | percentile in null |",
             "|---|---|---|---|---|---|"]
    pct = []
    for k, mt in zip(cases, max_t):
        nm = null_max[k["opaque_id"]]
        n_sig = sum(abs(v["train_t"]) > hurdle for v in k["candidate_t"].values())
        pct.append(float((nm <= mt).mean()))
        lines.append(f"| {k['case_id']} | `{k['opaque_id']}` | {mt:.2f} | {n_sig} | {(nm > hurdle).mean():.2f} | {pct[-1]:.2f} |")
    lines += ["", f"Cases with some |t| > {hurdle}: {int((max_t > hurdle).sum())} of {len(cases)} (null: {p_null:.0%}). "
              f"Percentiles in the null should look uniform. All {len(all_t)} candidate t's: mean {all_t.mean():.2f}, "
              f"sd {all_t.std(ddof=1):.2f} (null: 0, 1).", "",
              "![tier 0 max t](tier0_max_t_hist.png)", "", "![tier 0 QQ](tier0_qq.png)", ""]

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    x = np.linspace(0, 5, 400)
    ax.hist(pooled, bins=50, range=(0, 5), density=True, color="#d9e3ef", label=f"reshuffle null ({len(pooled):,}, pooled)")
    pdf = n_cand * (2 * norm.cdf(x) - 1) ** (n_cand - 1) * 2 * norm.pdf(x)  # d/dx (2 Phi - 1)^n
    ax.plot(x, pdf, color="#888888", lw=1.5, label=f"max of {n_cand} independent |N(0,1)|")
    ax.plot(max_t, np.zeros_like(max_t), "|", color="#3b6ea5", ms=40, mew=2.5, label=f"observed ({len(cases)} cases)")
    ax.axvline(hurdle, color="#c0392b", lw=1, ls="--", label=f"{hurdle}")
    _plot_style(ax, "Tier 0: largest |t| among the candidates", "max |t| per case")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "tier0_max_t_hist.png", dpi=130, metadata={"Software": None})
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    srt = np.sort(all_t)
    q = norm.ppf((np.arange(1, len(srt) + 1) - 0.5) / len(srt))
    lim = max(3.0, np.abs(srt).max() + 0.3)
    ax.plot([-lim, lim], [-lim, lim], color="#888888", lw=1)
    ax.plot(q, srt, "o", color="#3b6ea5", ms=4)
    _plot_style(ax, f"Tier 0: {len(srt)} candidate t's vs N(0,1)", "normal quantile")
    ax.set_ylabel("observed training t")
    fig.tight_layout()
    fig.savefig(out / "tier0_qq.png", dpi=130, metadata={"Software": None})
    plt.close(fig)
    return lines


def _leakage_checks(suite_dir: Path, manifest: dict, keys: dict) -> dict[str, bool]:
    embargo = set(manifest["split"]["embargo"])
    human_ids = [c["case_id"] for c in manifest["cases"]]
    ok = {k: True for k in [
        "train and holdout months disjoint, train before holdout",
        "embargo month in neither split",
        "case dir holds only brief.md, case.json, train.parquet",
        "case files mention no tier, human ID, real signal name, seed",
        "train and holdout files have identical columns",
    ]}
    for oid, key in keys.items():
        case_dir = suite_dir / "cases" / oid
        tr = pd.read_parquet(case_dir / "train.parquet")
        ho = pd.read_parquet(suite_dir / "holdout" / oid / "holdout.parquet")
        tm, hm = set(tr["month"]), set(ho["month"])
        ok["train and holdout months disjoint, train before holdout"] &= not (tm & hm) and max(tm) < min(hm)
        ok["embargo month in neither split"] &= not (embargo & (tm | hm))
        ok["case dir holds only brief.md, case.json, train.parquet"] &= {p.name for p in case_dir.iterdir()} == CASE_FILES
        ok["train and holdout files have identical columns"] &= list(tr.columns) == list(ho.columns)

        text = (case_dir / "brief.md").read_text() + (case_dir / "case.json").read_text()
        forbidden = [r"\btier\b", r"\bplanted\b", key["case_seed"][:16]] + \
                    [rf"(?<![\w-]){re.escape(h)}(?![\w-])" for h in human_ids] + \
                    [acronym_pattern(s) for s in key["candidates"].values() if not is_plain_word(s)]
        hits = [f for f in forbidden if re.search(f, text, flags=re.IGNORECASE if "tier" in f or "planted" in f else 0)]
        if hits:
            log.error("case %s: forbidden strings in agent-visible files: %s", oid, hits)
        ok["case files mention no tier, human ID, real signal name, seed"] &= not hits
    return ok
