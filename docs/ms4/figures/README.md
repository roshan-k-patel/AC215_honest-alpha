# Review figures

These figures describe the 72 primary confirmation runs (`repeat == 0`) in [the committed CSV](../evidence/live-confirmation-cases.csv). They exclude pilots and repeat runs. Failure outcomes remain in denominators. Four independent seed blocks are reused across six cells; bars are descriptive counts, with no misleading pooled independence assumption.

| Figure | Purpose | Export |
|---|---|---|
| Primary tradeoff | False-claim cases versus genuine-variable retention; calls out the pre-audit failure | [PNG](primary-tradeoff.png), [SVG](primary-tradeoff.svg), [PDF](primary-tradeoff.pdf) |
| Correlation breakdown | Copy false claims and retention of both genuine overlapping signals at two correlations | [PNG](correlation-breakdown.png), [SVG](correlation-breakdown.svg), [PDF](correlation-breakdown.pdf) |

From the repository root:

```sh
uv run --with matplotlib==3.10.8 python scripts/ms4_review_figures.py
```

This reads saved results and makes no model calls. [source-values.json](source-values.json) contains the computed bar values. The generator asserts case counts and denominators. Detailed intervals remain in [the study summary](../evidence/live-evaluation-summary.json). For a compact presentation, use the primary figure; keep the correlation figure available for questions. Do not present the 24-to-26 difference as an audit-prompt improvement.
