import numpy as np
import pandas as pd
import pytest

from generator.config import Universe, Window
from generator.universe import apply_universe

WINDOW = Window(start=199001, end=199002)


def _panel():
    return pd.DataFrame({
        "permno": [1, 2, 3, 4, 1, 2],
        "month": [199001] * 4 + [199002] * 2,
        "ret_next": [0.01, 0.02, np.nan, 0.03, 0.0, 0.01],
        "BM": [-0.5, np.nan, 0.2, -np.inf, 0.1, 1.2],  # log(B/M): negative is fine, -inf is B = 0
    })


def test_require_finite_drops_missing_and_infinite_bm():
    uni = Universe(require_finite=["BM"], min_price=None, min_size_pctile=None, size_breakpoints="all")
    out = apply_universe(_panel(), WINDOW, uni)
    assert list(zip(out["month"], out["permno"])) == [(199001, 1), (199002, 1), (199002, 2)]


def test_require_finite_missing_column_is_an_error():
    uni = Universe(require_finite=["Nope"], min_price=None, min_size_pctile=None, size_breakpoints="all")
    with pytest.raises(ValueError, match="Nope"):
        apply_universe(_panel(), WINDOW, uni)


def test_arrow_prefilter_matches_apply_universe(tmp_path):
    """Reading with the Arrow prefilter gives exactly the rows apply_universe keeps."""
    from generator.io import write_parquet
    from generator.universe import arrow_prefilter
    import pyarrow.parquet as pq

    uni = Universe(require_finite=["BM"], min_price=None, min_size_pctile=None, size_breakpoints="all")
    p = pd.concat([_panel(), _panel().assign(month=198912)])  # rows outside the window too
    write_parquet(p, tmp_path / "p.parquet")
    pre = pq.read_table(tmp_path / "p.parquet", filters=arrow_prefilter(WINDOW, uni)).to_pandas()
    pd.testing.assert_frame_equal(apply_universe(pre, WINDOW, uni), apply_universe(p, WINDOW, uni))
    assert len(pre) == len(apply_universe(p, WINDOW, uni))
