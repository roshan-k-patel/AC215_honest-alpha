#!/usr/bin/env python3
"""Reproduce docs/ms4/evaluation-plan.md. Run in the test_interface environment."""
import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/generator"), str(ROOT / "src/test_interface")]
import numpy as np
from generator.stats import bonferroni_hurdle, long_short
from test_interface.conditional import FULLY_EXPLAINED_R2, net_of


def statistic(month, target, other, returns, conditional):
    if conditional:
        net = net_of(month, target, [other])
        if net.median_r2 is not None and net.median_r2 > FULLY_EXPLAINED_R2:
            return 0.0
        target = net.score
    return long_short(month, target, returns).t


def wilson(k, n):
    z = 1.959963984540054
    p, d = k / n, 1 + z*z/n
    center = (p + z*z/(2*n)) / d
    width = z * np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return [float(center-width), float(center+width)]


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    threshold = bonferroni_hurdle(4)
    rows = []
    summary = []
    for mechanism in ("null", "copy", "overlap", "regime_change"):
        for rho in (0.0, 0.6, 0.9, 0.99):
            cases = []
            for seed in range(41000, 41020):
                rng = np.random.default_rng(seed)
                periods = []
                for months in (48, 24):
                    month = np.repeat(np.arange(months), 200)
                    v1 = rng.standard_normal(len(month))
                    v2 = rho*v1 + np.sqrt(1-rho*rho)*rng.standard_normal(len(month))
                    active = mechanism != "null" and not (mechanism == "regime_change" and months == 24)
                    returns = 0.05*rng.standard_normal(len(month))
                    if active:
                        returns += .008*v1
                        if mechanism in ("overlap", "regime_change"):
                            returns += .008*v2
                    periods.append((month, v1, v2, returns))
                case_rows = []
                for index, variable in enumerate(("V1", "V2")):
                    month, v1, v2, returns = periods[0]
                    values = (v1, v2)
                    plain = statistic(month, values[index], values[1-index], returns, False)
                    conditional = statistic(month, values[index], values[1-index], returns, True)
                    month, v1, v2, returns = periods[1]
                    values = (v1, v2)
                    later = statistic(month, values[index], values[1-index], returns, True)
                    plain_pass = abs(plain) >= threshold
                    conditional_pass = plain_pass and abs(conditional) >= threshold
                    later_pass = conditional_pass and abs(later) >= threshold and np.sign(later) == np.sign(conditional)
                    planted = mechanism != "null" and (variable == "V1" or mechanism != "copy")
                    row = dict(mechanism=mechanism, rho=rho, seed=seed, variable=variable,
                               planted=planted, plain_t=float(plain), conditional_t=float(conditional), later_t=float(later),
                               plain=bool(plain_pass), conditional=bool(conditional_pass), later=bool(later_pass))
                    rows.append(row)
                    case_rows.append(row)
                cases.append(case_rows)
            for method in ("plain", "conditional", "later"):
                false_cases = sum(any(r[method] and not r["planted"] for r in case) for case in cases)
                all_found = sum(all(r[method] for r in case if r["planted"]) for case in cases) if mechanism != "null" else None
                summary.append(dict(mechanism=mechanism, rho=rho, method=method, cases=len(cases),
                                    false_claim_cases=false_cases, false_claim_ci95=wilson(false_cases,len(cases)),
                                    all_planted_found=all_found, all_found_ci95=wilson(all_found,len(cases)) if all_found is not None else None))
    with (output / "conditional-cases.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    (output / "conditional-summary.json").write_text(json.dumps({"kind":"component diagnostic, not LLM evaluation", "threshold":threshold,"seeds":[41000,41019],"summary":summary},indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/ms4/evidence")
    main(parser.parse_args().output)
