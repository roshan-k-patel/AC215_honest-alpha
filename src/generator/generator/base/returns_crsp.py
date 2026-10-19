"""CRSP ret_next (the drop-in once WRDS works).

Input: a CRSP monthly stock file extract with permno, month (YYYYMM), ret, dlret, prc, shrout,
exchcd (one row per permno-month). Output columns merged into the panel:
    ret_next  return in the following month, delisting-adjusted: (1 + ret)(1 + dlret) - 1,
              with a missing ret but present dlret treated as ret = 0
    prc       |price| at the end of the month (negative CRSP prices are bid/ask midpoints)
    me        market equity |prc| * shrout / 1000 ($ millions)
    exchcd    exchange code (1 = NYSE), for NYSE size breakpoints
"""

from __future__ import annotations

import pandas as pd


def _next_month(yyyymm: pd.Series) -> pd.Series:
    y, m = yyyymm // 100, yyyymm % 100
    return (y + (m == 12)) * 100 + (m % 12) + 1


def crsp_columns(msf: pd.DataFrame) -> pd.DataFrame:
    """permno, month, prc, me, exchcd, ret_next (NaN where month t+1 is not in CRSP)."""
    ret = msf["ret"].where(msf["ret"].notna() | msf["dlret"].isna(), 0.0)
    ret_adj = (1 + ret) * (1 + msf["dlret"].fillna(0.0)) - 1
    # the adjusted return of month t+1 becomes ret_next of month t
    nxt = pd.DataFrame({"permno": msf["permno"], "month": msf["month"], "ret_next": ret_adj})
    cur = pd.DataFrame({
        "permno": msf["permno"], "month": msf["month"], "key_next": _next_month(msf["month"]),
        "prc": msf["prc"].abs(), "me": msf["prc"].abs() * msf["shrout"] / 1000, "exchcd": msf["exchcd"],
    })
    out = cur.merge(nxt.rename(columns={"month": "key_next"}), on=["permno", "key_next"], how="left")
    return out.drop(columns="key_next")
