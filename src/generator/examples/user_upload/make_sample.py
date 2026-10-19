"""Writes the sample upload for `generator prepare` (synthetic; safe to commit).

    uv run --project src/generator python src/generator/examples/user_upload/make_sample.py

A researcher's own panel: 150 firms x 96 months, string firm ids and YYYY-MM months (to
exercise the parsing), six characteristics with the researcher's names, and ret_next.
earnings_yield has a real effect on next-month returns; the others have none.
"""

from pathlib import Path

import numpy as np

from generator.synthetic import make_synthetic_panel

HERE = Path(__file__).parent
rng = np.random.default_rng(215)
p = make_synthetic_panel(rng, n_firms=150, n_months=96, n_signals=5, start=201201, missing_frac=0.05,
                         real_signal=("S03", 0.006))
names = {"S01": "accruals", "S02": "asset_growth", "S03": "earnings_yield", "S04": "short_interest",
         "S05": "analyst_dispersion", "Size": "log_size"}
out = p[["permno", "month", *names, "ret_next"]].rename(columns=names)
out.insert(0, "firm", "F" + (out.pop("permno") - 10000).astype(str).str.zfill(4))
out["month"] = out.pop("month").map(lambda m: f"{m // 100}-{m % 100:02d}")
out = out[["firm", "month", *names.values(), "ret_next"]].round(6)
out.to_csv(HERE / "panel.csv", index=False)
print(f"wrote {len(out):,} rows to {HERE / 'panel.csv'}")
