import json
from scipy import stats
from statsmodels.stats.multitest import multipletests

with open('/run/workspace/results.json') as f:
    results = json.load(f)
pvals = [float(2 * stats.t.sf(abs(r['size_adjusted_hac_t']), df=65)) for r in results]
adjusted = multipletests(pvals, method='holm')[1]
for r, pv in zip(results, adjusted):
    print(r['variable'], 'size-adjusted HAC Holm p =', round(float(pv), 6))
