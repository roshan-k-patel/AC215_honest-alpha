#!/usr/bin/env python3
"""Render descriptive review figures from the committed primary-run CSV.

Run: uv run --with matplotlib==3.10.8 python scripts/ms4_review_figures.py
No model calls, data generation, or edits to study records.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/ms4/figures'
ARMS = ['current', 'evidence_audit', 'no_conditional']
LABELS = ['Current audit\n+ conditional', 'Evidence audit\n+ conditional', 'Evidence audit\nwithout conditional']
COLORS = ['#176451', '#4c7c9f', '#bc713c']


def main():
    OUT.mkdir(exist_ok=True)
    with (ROOT / 'docs/ms4/evidence/live-confirmation-cases.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['repeat'] == '0']
    assert len(rows) == 72
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'figure.facecolor': '#faf9f5', 'axes.facecolor': '#faf9f5'})
    values = {}
    for arm in ARMS:
        rs = [r for r in rows if r['arm'] == arm]
        assert len(rs) == 24
        values[arm] = {
            'false_cases': sum(bool(json.loads(r['false_claims'] or '[]')) for r in rs),
            'true_found': sum(len(json.loads(r['true_found'] or '[]')) for r in rs),
            'true_possible': sum(len(json.loads(r['truth'])) for r in rs),
            'valid': sum(r['claim_valid'] == 'True' for r in rs),
        }
        assert values[arm]['true_possible'] == 32
    fig, axs = plt.subplots(1, 2, figsize=(12, 6.8))
    for ax, key, denominator, title in zip(axs, ['false_cases', 'true_found'], [24, 32],
            ['Cases with a structurally false claim ↓', 'Genuine variables retained ↑']):
        vals = [values[a][key] for a in ARMS]
        ax.bar(range(3), vals, color=COLORS, width=.62)
        ax.set_xticks(range(3), LABELS)
        ax.set_ylim(0, denominator * 1.16)
        ax.set_ylabel('Count (different denominators in each panel)')
        ax.set_title(title, fontsize=12, pad=16)
        for i, v in enumerate(vals):
            ax.text(i, v + denominator * .035, f'{v}/{denominator}', ha='center', fontweight='bold')
    fig.suptitle('Conditional testing trades fewer false claims for missed genuine signals', fontsize=15, y=.96)
    fig.text(.06, .10, 'Current: 23/24 valid runs; other arms: 24/24. The one pre-audit schema failure accounts for\n'
             'the entire 24 → 26 retention gap. All 23 completed current/evidence-audit pairs had identical claims.', fontsize=10)
    fig.text(.06, .035, 'Descriptive primary results: one model, four independent seed blocks across six cells.\n'
             'No independence-based pooled intervals or superiority claim. Failed runs remain in denominators.', fontsize=9, color='#444444')
    fig.subplots_adjust(bottom=.27, top=.83, wspace=.32)
    save(fig, 'primary-tradeoff')
    fig, axs = plt.subplots(1, 2, figsize=(12, 6.6))
    cells = {}
    for ax, mechanism, title in zip(axs, ['copy', 'overlap'],
            ['Copy cases: cases with a false claim ↓', 'Two genuine signals: both retained ↑']):
        for i, arm in enumerate(ARMS):
            vals = []
            for rho in [.6, .99]:
                rs = [r for r in rows if r['arm'] == arm and r['mechanism'] == mechanism and float(r['rho']) == rho]
                assert len(rs) == 4
                count = sum(bool(json.loads(r['false_claims'] or '[]')) if mechanism == 'copy' else
                            set(json.loads(r['truth'])).issubset(json.loads(r['true_found'] or '[]')) for r in rs)
                vals.append(count)
                cells[f'{mechanism}/{rho}/{arm}'] = count
            positions = [x + (i - 1) * .24 for x in range(2)]
            ax.bar(positions, vals, width=.22, color=COLORS[i], label=LABELS[i].replace('\n', ' '))
            for x, val in zip(positions, vals):
                ax.text(x, val + .10, f'{val}/4', ha='center', fontsize=10)
        ax.set_xticks([0, 1], ['Correlation 0.60', 'Correlation 0.99'])
        ax.set_ylim(0, 4.8)
        ax.set_yticks(range(5))
        ax.set_title(title, fontsize=12, pad=14)
        ax.set_ylabel('Cases out of four')
    fig.suptitle('High overlap exposes an unresolved attribution problem', fontsize=16, y=.96)
    handles, labels = axs[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(.5, .16), ncol=1, frameon=False, fontsize=10)
    fig.text(.06, .07, 'At correlation 0.99, both conditional arms lost one genuine contributor in every overlap case.\n'
             'Four cases per cell: even 0/4 has an upper 95% Wilson bound of about 49%. Warnings do not fix identification.', fontsize=10)
    fig.subplots_adjust(bottom=.34, top=.83, wspace=.28)
    save(fig, 'correlation-breakdown')
    (OUT / 'source-values.json').write_text(json.dumps({'source': 'docs/ms4/evidence/live-confirmation-cases.csv',
            'filter': 'repeat == 0', 'primary': values, 'cells': cells}, indent=2) + '\n')


def save(fig, name):
    for suffix in ['png', 'svg', 'pdf']:
        fig.savefig(OUT / f'{name}.{suffix}', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
