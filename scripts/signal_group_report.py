#!/usr/bin/env python3
"""Reproduce descriptive tables from the saved group-policy experiment."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/extensions'


def main():
    source=ROOT/'data/signal-groups-v1'
    rows=json.loads((source/'results.json').read_text())
    assert len(rows)==60 and len({r['run_id'] for r in rows})==60
    table=[]
    for mechanism,rho in sorted({(r['mechanism'],r['rho']) for r in rows}):
        rs=[r for r in rows if (r['mechanism'],r['rho'])==(mechanism,rho)]
        assert len(rs)==10
        table.append({'mechanism':mechanism,'rho':rho,'runs':len(rs),
            'valid':sum(bool(r['claim_valid']) for r in rs),
            'baseline_false_cases':sum(bool(r['baseline_false']) for r in rs),
            'baseline_true':sum(len(r['baseline_true']) for r in rs),
            'possible_true':sum(len(r['truth']) for r in rs),
            'standalone_false_cases':sum(bool(r['standalone_false']) for r in rs),
            'standalone_true':sum(len(r['standalone_true']) for r in rs),
            'ambiguous_groups':sum(r['ambiguous_groups'] for r in rs),
            'unsupported_groups':sum(r['unsupported_groups'] for r in rs)})
    records=[json.loads((source/'runs'/r['run_id']/'run.json').read_text()) for r in rows]
    summary={'n_runs':len(rows),'valid':sum(bool(r['claim_valid']) for r in rows),'seed_blocks':10,
             'model_calls':sum(r['counts']['model_calls'] for r in records),
             'recorded_cost_usd':sum(r['usage']['cost_usd'] for r in records),
             'counted_looks':sum(r['looks_counted'] for r in records),'cells':table}
    (OUT/'evidence').mkdir(parents=True,exist_ok=True)
    (OUT/'evidence/signal-groups-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    lines=['# Correlated-signal experiment: measured reporting tradeoff','',
        '**Decision: keep experimental.** Ambiguity sets can make individual attribution more honest, but this does not improve statistical discovery or recover missed contributors. The original selection procedure, model calls and counted tests are unchanged.','',
        f"Executed {summary['n_runs']} fresh real-model investigations; {summary['valid']} valid, {summary['model_calls']} model calls, ${summary['recorded_cost_usd']:.6f} recorded usage, {summary['counted_looks']} counted looks. Ten independent seed blocks reused across six cells; one model. All outcomes retained.",'',
        '| Cell | Valid / 10 | Baseline false-claim cases | Baseline genuine retained / possible | Alternative standalone false cases | Alternative genuine standalone | Ambiguous groups | Unsupported groups |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for t in table:
        lines.append(f"| {t['mechanism']} / {t['rho']} | {t['valid']} | {t['baseline_false_cases']} | {t['baseline_true']} / {t['possible_true']} | {t['standalone_false_cases']} | {t['standalone_true']} | {t['ambiguous_groups']} | {t['unsupported_groups']} |")
    lines += ['', '## Interpretation','',
        'A group says that a retained marginal association exists among linked predictors and individual effects remain unresolved. It does not say that every member is genuine. A group is marked unsupported when none of its members is planted in this synthetic construction; that is a different, weaker target than correct individual identification. Reduced standalone false claims obtained by withholding individual claims must not be presented as an accuracy gain at equal specificity.', '',
        'Grouping uses successful **direct one-control** conditional tests with R² ≥ .9, never multiple-regression R² as if it were pairwise correlation. Connected components need not be mutually equivalent pairs. Groups without retained support are not resurrected. Low-overlap copies remain a problem when this threshold does not trigger. Null cases and ungrouped cases retain the baseline output. Regime-change truth here concerns the research period; this experiment makes no future-validation claim.', '',
        'Ten seeds per cell are more than the earlier four, but still small. The shared seed-block structure prevents treating all 60 runs as independent observations. This is one model and an exploratory reporting-policy study, not a powered confirmation, evidence of causal identification, a second-model robustness study, or a proposal to promote a new default.', '',
        '## Observed decision tradeoff','',
        'In this fresh sample the baseline made zero false individual claims. Grouping therefore had no false attribution to remove. It replaced 21 retained genuine individual associations with 19 ambiguity sets: standalone genuine associations fell from 69/80 to 48/80. No group lacked a planted member, but that weaker target does not establish improved specificity or discovery. The alternative is more conservative, including in cases where the baseline selected the correct source. Do not promote it as the default on this evidence.', '',
        'Two schema-invalid investigations remain in the denominators (one high-overlap case and one regime-change case). They stopped before any statistical test. These are operational failures, not evidence of no signal. No retries were used to erase them. The study cost was $0.1488556. All 520 test rows reconcile with run counts; the grouping sidecar adds no statistical looks.', '',
        '## What was built','',
        '- `harness.signal_groups.group_report`: deterministic, evidence-linked alternative report. Original claim.json is preserved.',
        '- `stages/08_signal_groups.json`: explicit ambiguous groups, retained representatives, deferred individual attributions, remaining standalone associations and supporting test hashes.',
        '- Unit checks for copied-signal deferral, rejected/weak/multivariate evidence, and no resurrection without support. The full harness suite passes 100 tests.',
        '- Frozen protocol, fresh seed generator, real OpenRouter/MCP execution, case-level results and raw stage/transcript evidence.', '',
        '## Reproduce and inspect','',
        '[Frozen plan](signal-groups-plan.md) · [Summary](evidence/signal-groups-summary.json) · [Case-level records](evidence/signal-groups-results.json) · [Run archive](evidence/signal-groups-runs.zip) · [Ledger reconciliation](evidence/signal-groups-ledger.json).', '',
        'Extract the archive under `data/signal-groups-v1/` and run `python scripts/signal_group_report.py` to reproduce this report. Re-executing `scripts/signal_group_experiment.py` needs private provider credentials, PostgreSQL, and the harness environment with test-service dependencies; it makes paid calls. The fixed $2 guard and source revision are in plan.json. Raw panels are excluded; the existing deterministic case generator recreates them. No credentials are included.', '',
        'These changes live on `experiment/correlated-signal-groups`, based on MS4 commit d3c715e. They are separate from the product holdout extension and are not merged into MS4.']
    (OUT/'signal-groups-results.md').write_text('\n'.join(lines)+'\n')
    (OUT/'evidence/signal-groups-results.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
