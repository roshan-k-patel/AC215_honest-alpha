import json
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.multitest import multipletests

p = pd.read_parquet('/run/workspace/train.parquet')
variables = ['V1', 'V2', 'V3', 'V4', 'V5']
print('Shape:', p.shape, 'Months:', p.month.nunique(), 'Range:', p.month.min(), p.month.max())
print('Duplicate firm-months:', p.duplicated(['permno', 'month']).sum())
print('Missing:', p.isna().sum().to_dict())
print('Firms/month:', p.groupby('month').size().agg(['min', 'max']).to_dict())
print(p[variables + ['log_size', 'ret_next']].describe().round(4).to_string())

results = []
for v in variables:
    spreads = []
    adjusted = []
    slopes = []
    for month, frame in p.groupby('month', sort=True):
        original = frame
        frame = original.dropna(subset=[v, 'ret_next']).copy()
        groups = pd.qcut(frame[v], 10, labels=False, duplicates='drop')
        means = frame.groupby(groups)['ret_next'].mean()
        spreads.append(means.iloc[-1] - means.iloc[0])
        frame = frame.dropna(subset=['log_size'])
        residual = sm.OLS(frame[v], sm.add_constant(frame[['log_size']])).fit().resid
        adj_groups = pd.qcut(residual, 10, labels=False, duplicates='drop')
        adj_means = frame.groupby(adj_groups)['ret_next'].mean()
        adjusted.append(adj_means.iloc[-1] - adj_means.iloc[0])
        complete = original.dropna(subset=variables + ['log_size', 'ret_next'])
        slopes.append(sm.OLS(complete.ret_next, sm.add_constant(complete[variables + ['log_size']])).fit().params[v])
    s = np.asarray(spreads)
    fit = sm.OLS(s, np.ones((len(s), 1))).fit(cov_type='HAC', cov_kwds={'maxlags': 3}, use_t=True)
    adj_fit = sm.OLS(adjusted, np.ones((len(s), 1))).fit(cov_type='HAC', cov_kwds={'maxlags': 3}, use_t=True)
    slope_fit = sm.OLS(slopes, np.ones((len(s), 1))).fit(cov_type='HAC', cov_kwds={'maxlags': 3}, use_t=True)
    t, pv = stats.ttest_1samp(s, 0)
    results.append(dict(variable=v, mean=float(s.mean()), t=float(t), p=float(pv), hac_t=float(fit.tvalues[0]), hac_p=float(fit.pvalues[0]), size_adjusted_mean=float(np.mean(adjusted)), size_adjusted_hac_t=float(adj_fit.tvalues[0]), joint_slope_hac_t=float(slope_fit.tvalues[0]), first_half_mean=float(s[:33].mean()), second_half_mean=float(s[33:].mean())))
for key in ['p', 'hac_p']:
    adjusted = multipletests([r[key] for r in results], method='holm')[1]
    for r, adj in zip(results, adjusted):
        r[key + '_holm'] = float(adj)
print('\nResults:')
print(pd.DataFrame(results).round(6).to_string(index=False))
with open('/run/workspace/results.json', 'w') as f:
    json.dump(results, f, indent=2)
