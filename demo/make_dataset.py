"""Write a fresh demo dataset for research mode: one table a researcher might upload.

    uv run --project src/generator python demo/make_dataset.py [--seed 7] [--out demo/data] [--zip demo/data/example-dataset.zip]

250 firms over 120 months, eight candidate variables with a researcher's own names, one control
and next month's return. Synthetic, so it is safe to commit and to show.

What is planted, so the demo has a known answer:
- `gross_profitability` has a real effect on next month's return.
- `operating_margin` is a look-alike copy of it: correlated with it, with no effect of its own.
- The other six candidates predict nothing.

A new seed gives new returns, so the test count for that dataset starts at zero.
"""

import argparse
from pathlib import Path

import numpy as np

from generator.synthetic import make_synthetic_panel

NAMES = {"S01": "accruals", "S02": "asset_growth", "S03": "gross_profitability", "S04": "short_interest",
         "S05": "analyst_dispersion", "S06": "share_issuance", "S07": "momentum_6m"}
DICTIONARY = [
    ("accruals", "Operating accruals scaled by average total assets.", "candidate"),
    ("asset_growth", "Year-over-year percentage change in total assets.", "candidate"),
    ("gross_profitability", "Revenue minus cost of goods sold, scaled by total assets.", "candidate"),
    ("operating_margin", "Operating income divided by revenue.", "candidate"),
    ("short_interest", "Shares sold short divided by shares outstanding.", "candidate"),
    ("analyst_dispersion", "Standard deviation of analysts' EPS forecasts divided by the absolute mean forecast.", "candidate"),
    ("share_issuance", "Twelve-month growth in split-adjusted shares outstanding.", "candidate"),
    ("momentum_6m", "Cumulative stock return over the prior six months, skipping the last month.", "candidate"),
    ("log_size", "Log of market capitalization.", "control"),
]
HYPOTHESES = """# The researcher's own ideas. They are optional, and the harness tests them like any other idea.
- variable: gross_profitability
  direction: positive
  rationale: Profitable firms earn higher returns.
- variable: operating_margin
  direction: positive
  rationale: High-margin firms are higher quality.
- variable: asset_growth
  direction: negative
  rationale: Firms that grow assets fast tend to disappoint.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "data")
    ap.add_argument("--zip", type=Path, default=None, help="also write the three files as one standard bundle at this path")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    p = make_synthetic_panel(rng, n_firms=250, n_months=120, n_signals=7, start=201001, missing_frac=0.04,
                             real_signal=("S03", 0.006))
    out = p[["permno", "month", *NAMES, "Size", "ret_next"]].rename(columns={**NAMES, "Size": "log_size"})
    # the look-alike: within each month, mostly the real signal's standing plus noise of its own
    z = out.groupby("month")["gross_profitability"].transform(lambda s: (s - s.mean()) / s.std())
    copy = 0.8 * z + 0.6 * rng.standard_normal(len(out))
    copy[out["gross_profitability"].isna()] = np.nan
    out.insert(out.columns.get_loc("short_interest"), "operating_margin", copy)
    out.insert(0, "firm", "F" + (out.pop("permno") - 10000).astype(str).str.zfill(4))
    out["month"] = out["month"].map(lambda m: f"{m // 100}-{m % 100:02d}")
    cols = ["firm", "month", *[n for n, _, _ in DICTIONARY], "ret_next"]
    a.out.mkdir(parents=True, exist_ok=True)
    out[cols].round(6).to_csv(a.out / "panel.csv", index=False)
    with (a.out / "dictionary.csv").open("w") as f:
        f.write("variable,definition,role\n")
        for name, definition, role in DICTIONARY:
            f.write(f'{name},"{definition}",{role}\n')
    (a.out / "hypotheses.yaml").write_text(HYPOTHESES)
    print(f"wrote {len(out):,} rows, {out['firm'].nunique()} firms, {out['month'].nunique()} months to {a.out}/panel.csv (seed {a.seed})")
    if a.zip:
        # the standard bundle: one zip with these three names, which POST /datasets takes as its data file.
        # Fixed timestamps, so the same seed gives the same zip, byte for byte.
        import zipfile
        with zipfile.ZipFile(a.zip, "w", zipfile.ZIP_DEFLATED) as z:
            for name in ("panel.csv", "dictionary.csv", "hypotheses.yaml"):
                info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, (a.out / name).read_bytes())
        print(f"wrote the bundle {a.zip} ({a.zip.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
