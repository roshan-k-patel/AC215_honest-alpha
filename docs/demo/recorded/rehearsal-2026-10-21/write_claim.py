import json
from pathlib import Path

import jsonschema
from statsmodels.stats.multitest import multipletests

root = Path('/run/workspace')
case = json.loads((root / 'case.json').read_text())
results = json.loads((root / 'analysis_results.json').read_text())
adjusted_p = multipletests([r['size_resid_p'] for r in results], method='holm')[1]
selected = [r for r, p in zip(results, adjusted_p)
            if r['raw_p_holm'] < 0.05 and p < 0.05
            and r['raw_mean'] * r['size_resid_mean'] > 0]
claims = []
for r in selected:
    claims.append({
        'variable': r['variable'],
        'direction': 'positive' if r['raw_mean'] > 0 else 'negative',
        'test': {'kind': 'decile_long_short', 'n_groups': 10,
                 'weighting': 'equal', 'controls': [],
                 'start': 201201, 'end': 201706},
        't_stat': r['raw_t'],
        'rationale': (
            f"Monthly equal-weight highest-minus-lowest decile return spread averages "
            f"{r['raw_mean']:.8f}; two-sided intercept test across 66 months, "
            f"Newey-West HAC with 6 lags and t(65) reference: p={r['raw_p']:.8g}, "
            f"Holm p across all five candidates={r['raw_p_holm']:.8g}. "
            f"Sorting on monthly residuals after regressing the candidate on log_size "
            f"also supports the direction (HAC(6) t={r['size_resid_t']:.6f}); "
            f"this size-adjusted check also survives Holm correction across five variables."
        )
    })
output = {
    'case_id': case['case_id'],
    'claims': claims,
    'notes': (
        'All five candidates tested two-sided over the full sample, with no sign imposed by the hypotheses. '
        'Each month, pandas qcut defines ten candidate-sorted portfolios using nonmissing candidate and return observations; '
        'returns are equal-weighted and the spread is high minus low. t_stat uses HAC(6), not an independent-firm pooled test. '
        'Claims require Holm family-wise p<0.05 both in the primary family and in a size-residualized robustness family, with matching signs. '
        'V2 and V5 pass the primary correction, but fail the corrected size check; V1 and V4 fail the primary correction. '
        'Size checks use complete cases for the candidate, return, and log_size. No missing values are imputed. '
        'V3 has positive raw spreads in both chronological halves and remains significant using HAC lags 3 and 12. '
        'These are in-sample predictive associations, not causal claims or independently validated out-of-sample performance.'
    )
}
jsonschema.validate(output, case['claim_schema'])
(root / 'claim.json').write_text(json.dumps(output, indent=2) + '\n')
