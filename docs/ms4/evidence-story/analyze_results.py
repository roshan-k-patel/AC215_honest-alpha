"""Recompute the presentation's descriptive MS4 experiment results, without model calls."""
import collections
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def summarize(rows):
    out = {}
    for arm in sorted({r['arm'] for r in rows}):
        first = [r for r in rows if r['arm'] == arm and r['repeat'] == 0]
        def metrics(rs):
            return dict(attempts=len(rs), valid=sum(r['claim_valid'] for r in rs),
                        false_claim_cases=sum(bool(set(r['claimed'])-set(r['truth'])) for r in rs if r['claim_valid']),
                        true_predictors=sum(len(set(r['claimed'])&set(r['truth'])) for r in rs if r['claim_valid']),
                        planted_predictors=sum(len(r['truth']) for r in rs),
                        later_passed=sum(len(r['future_passed']) for r in rs))
        out[arm] = dict(overall=metrics(first), mechanisms={m:metrics([r for r in first if r['mechanism']==m]) for m in sorted({r['mechanism'] for r in first})})
    return out

if __name__ == '__main__':
    records=json.loads((HERE/'experiment-records.json').read_text())
    result=summarize(records['records'])
    print(json.dumps(result,indent=2))
    expected=json.loads((HERE/'experiment-summary.json').read_text())
    assert result==expected, 'Presentation counts disagree with records'
