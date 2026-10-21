"""Read-only access to cases: eval cases under data/suite/<v>/cases/<id>/ and prepared user uploads
under data/prepared/<hash>/cases/<u-id>/. Only case.json and train.parquet are ever read; the
holdout and the answer keys are not mounted into this container."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class Case:
    case_id: str
    dir: Path
    meta: dict

    @property
    def kind(self) -> str:
        return "user" if self.meta.get("dataset_kind") == "user" or self.case_id.startswith("u-") else "eval"

    @property
    def candidates(self) -> list[str]:
        return [c["variable"] for c in self.meta["candidates"]]

    @property
    def controls(self) -> list[str]:
        return [c["variable"] for c in self.meta["controls"]]

    @property
    def train_months(self) -> tuple[int, int]:
        tm = self.meta["train_months"]
        return int(tm["start"]), int(tm["end"])

    def frame(self) -> pd.DataFrame:
        return _load_frame(str(self.dir / "train.parquet"))


@lru_cache(maxsize=8)
def _load_frame(path: str) -> pd.DataFrame:
    return pd.read_parquet(path)


class CaseStore:
    def __init__(self, roots: tuple[Path, ...]):
        self.roots = roots

    def _dirs(self):
        for root in self.roots:
            if not root.exists():
                continue
            # suite layout: <root>/<case_id>/case.json ; prepared layout: <root>/<hash>/cases/<u-id>/case.json
            for p in sorted(root.glob("*/case.json")):
                yield p.parent
            for p in sorted(root.glob("*/cases/*/case.json")):
                yield p.parent

    def list(self) -> list[dict]:
        out = []
        for d in self._dirs():
            meta = json.loads((d / "case.json").read_text())
            out.append({"case_id": meta["case_id"], "candidates": [c["variable"] for c in meta["candidates"]],
                        "controls": [c["variable"] for c in meta["controls"]], "train_months": meta["train_months"],
                        "dataset_kind": meta.get("dataset_kind", "eval")})
        return out

    def get(self, case_id: str) -> Case | None:
        for d in self._dirs():
            if d.name == case_id:
                return Case(case_id=case_id, dir=d, meta=json.loads((d / "case.json").read_text()))
        return None
