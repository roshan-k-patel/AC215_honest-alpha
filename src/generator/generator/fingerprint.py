"""Dataset fingerprint: a content hash of a prepared panel.

Every eval case and every prepared user dataset records one in case.json. Two runs with the
same fingerprint searched the same data, so tests from earlier runs can be counted toward
the multiple-testing hurdle of later ones (the harness/platform does the counting).

It hashes content, not file bytes, so it does not change with the Parquet writer, its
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
