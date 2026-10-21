"""Dataset fingerprint: a content hash of a prepared panel.

Every eval case and every prepared user dataset records one in case.json. Two runs with the
same fingerprint searched the same data, so tests from earlier runs can be counted toward
the multiple-testing hurdle of later ones (the harness/platform does the counting).

It hashes content instead of file bytes, so it does not change with the Parquet writer, its
compression or library versions:
    sha256 over, for each column in order: name, dtype, and the values as little-endian
    bytes (floats as float64 with every NaN in one canonical form; strings UTF-8,
    length-prefixed), with rows in canonical (month, firm) order.
Column order is part of the content (it is what the researcher sees).
"""

from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

VERSION = "fp1"  # bump if the recipe changes; stored as a prefix: "fp1:<hex>"


def dataset_fingerprint(df: pd.DataFrame, sort_by: list[str] | None = None) -> str:
    if sort_by:
        df = df.sort_values(sort_by, kind="mergesort")
    h = hashlib.sha256(f"{VERSION}:{len(df)}".encode())
    for col in df.columns:
        values = df[col]
        h.update(f"|{col}|".encode())
        if pd.api.types.is_bool_dtype(values) or pd.api.types.is_integer_dtype(values):
            h.update(b"int")
            h.update(values.to_numpy(dtype="<i8").tobytes())
        elif pd.api.types.is_float_dtype(values):
            h.update(b"float")
            x = values.to_numpy(dtype="<f8").copy()
            x[np.isnan(x)] = np.nan  # one NaN bit pattern
            h.update(x.tobytes())
        else:
            h.update(b"str")
            for v in values.astype(object):
                b = b"\x00" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v).encode()
                h.update(len(b).to_bytes(8, "little") + b)
    return f"{VERSION}:{h.hexdigest()}"


PANEL_VERSION = "rp1"  # bump if the recipe changes; stored as a prefix: "rp1:<hex>"


def return_panel_id(df: pd.DataFrame, firm: str = "permno", month: str = "month", ret: str = "ret_next") -> str:
    """Hash of the outcome alone: the sorted (firm, month, next-month return) triples.

    The multiple-testing family is keyed on this id (test-interface design, decisions 3).
    The dataset fingerprint changes when a predictor column is added or a row dropped,
    while the returns being mined stay the same; this id stays the same too, so a
    re-upload cannot reset the test count. Returns are hashed as float32 so a float64
    re-export of the same panel gives the same id. Firm ids are hashed as integers when
    the column is integer, else as strings.
    """
    x = df[[firm, month, ret]].sort_values([month, firm], kind="mergesort")
    h = hashlib.sha256(f"{PANEL_VERSION}:{len(x)}".encode())
    firms = x[firm]
    if pd.api.types.is_integer_dtype(firms):
        h.update(b"int" + firms.to_numpy(dtype="<i8").tobytes())
    else:
        h.update(b"str")
        for v in firms.astype(str):
            b = v.encode()
            h.update(len(b).to_bytes(8, "little") + b)
    h.update(x[month].to_numpy(dtype="<i8").tobytes())
    r = x[ret].to_numpy(dtype="<f4").copy()
    r[np.isnan(r)] = np.nan  # one NaN bit pattern
    h.update(r.tobytes())
    return f"{PANEL_VERSION}:{h.hexdigest()}"
