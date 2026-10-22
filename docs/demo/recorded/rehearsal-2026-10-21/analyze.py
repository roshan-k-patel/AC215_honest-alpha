import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

D = pd.read_parquet('/run/workspace/train.parquet')
V = ['V1', 'V2', 'V3', 'V4', 'V5']
print('Shape:', D.shape, 'Months:', D.month.nunique(), 'Range:', D.month.min(), D.month.max())
print('Duplicate firm-months:', D.duplicated(['permno', 'month']).sum())
print('Missing:', D.isna().sum().to_dict())
print('Firms per month:', D.groupby('month').size().agg(['min', 'max']).to_dict())
print('Summary:')
print(D[V + ['log_size', 'ret_next']].describe().loc[['mean', 'std', 'min', 'max']].round(4).to_string())

# Fixed primary family: five equal-weight, top-minus-bottom decile tests.
# Month is the sampling unit; HAC(6) allows serial dependence.
results = []
for v in V:
    spreads = []
    adjusted = []
    slopes = []
    for month, g in D.groupby('month', sort=True):
        g = g.dropna(subset=[v, 'ret_next']).copy()
        decile = pd.qcut(g[v], 10, labels=False, duplicates='drop')
        low, high = decile == decile.min(), decile == decile.max()
        spreads.append(g.loc[high, 'ret_next'].mean() - g.loc[low, 'ret_next'].mean())
        g = g.dropna(subset=['log_size']).copy()
        # Residualizing the sorting variable tests incremental information beyond size.
        residual = sm.OLS(g[v], sm.add_constant(g[['log_size']])).fit().resid
        adj_decile = pd.qcut(residual, 10, labels=False, duplicates='drop')
        adjusted.append(g.loc[adj_decile == adj_decile.max(), 'ret_next'].mean()
                        - g.loc[adj_decile == adj_decile.min(), 'ret_next'].mean())
        slopes.append(sm.OLS(g.ret_next, sm.add_constant(g[[v, 'log_size']])).fit().params[v])
    row = {'variable': v}
    for label, values in [('raw', spreads), ('size_resid', adjusted), ('fm_size', slopes)]:
        fit = sm.OLS(values, np.ones((len(values), 1))).fit(cov_type='HAC', cov_kwds={'maxlags': 6}, use_t=True)
        iid = sm.OLS(values, np.ones((len(values), 1))).fit()
        row.update({label+'_mean': float(fit.params[0]), label+'_t': float(fit.tvalues[0]),
                    label+'_p': float(fit.pvalues[0])})
        if label == 'raw':
            row['raw_iid_t'] = float(iid.tvalues[0])
            row['first_half_mean'] = float(np.mean(values[:33]))
            row['second_half_mean'] = float(np.mean(values[33:]))
            for lag in [3, 12]:
                robust = sm.OLS(values, np.ones((len(values), 1))).fit(cov_type='HAC', cov_kwds={'maxlags': lag}, use_t=True)
                row[f'raw_t_hac{lag}'] = float(robust.tvalues[0])
    results.append(row)
R = pd.DataFrame(results)
R['raw_p_holm'] = multipletests(R.raw_p, method='holm')[1]
print('\nResults:')
print(R.round(6).to_string(index=False))
R.to_json('/run/workspace/analysis_results.json', orient='records', indent=2)
