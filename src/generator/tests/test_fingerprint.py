import numpy as np
import pandas as pd

from generator.fingerprint import dataset_fingerprint


def _df():
    return pd.DataFrame({"permno": [2, 1, 1], "month": [199001, 199001, 199002],
                         "V1": np.array([0.5, np.nan, 1.0], dtype="float32"), "ret_next": [0.01, -0.02, 0.0]})


def test_fingerprint_is_content_based():
    a = dataset_fingerprint(_df(), sort_by=["month", "permno"])
    shuffled = _df().iloc[[2, 0, 1]]
    assert dataset_fingerprint(shuffled, sort_by=["month", "permno"]) == a       # row order normalized
    assert dataset_fingerprint(_df().astype({"V1": "float64"}), sort_by=["month", "permno"]) == a  # storage type
    assert a.startswith("fp1:")


def test_fingerprint_changes_with_any_value_or_name():
    a = dataset_fingerprint(_df())
    d = _df(); d.loc[0, "ret_next"] = 0.0100001
    assert dataset_fingerprint(d) != a
    assert dataset_fingerprint(_df().rename(columns={"V1": "V2"})) != a


def test_return_panel_id_keys_on_returns_only():
    from generator.fingerprint import return_panel_id
    a = return_panel_id(_df())
    assert a.startswith("rp1:")
    assert return_panel_id(_df().iloc[[2, 0, 1]]) == a                      # row order normalized
    extra = _df(); extra["V9"] = 1.0
    assert return_panel_id(extra) == a and dataset_fingerprint(extra) != dataset_fingerprint(_df())  # new predictor: same family
    assert return_panel_id(_df().astype({"ret_next": "float32"})) == a       # storage type
    d = _df(); d.loc[0, "ret_next"] = 0.02
    assert return_panel_id(d) != a                                           # different returns: different family
    assert return_panel_id(_df().iloc[:2]) != a                              # dropped row: different panel
