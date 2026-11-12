"""Typed model of specs/suite_v*.yaml.

All suite settings live in the YAML; code reads them only through these models.
`extra="forbid"` makes a typo in the YAML an error instead of a silently ignored key.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Window(_Strict):
    start: int  # month as a YYYYMM integer, inclusive
    end: int

    @model_validator(mode="after")
    def _check(self) -> Window:
        for v in (self.start, self.end):
            if not 1 <= v % 100 <= 12:
                raise ValueError(f"window month {v} is not YYYYMM")
        if self.start > self.end:
            raise ValueError("window start after end")
        return self


class Universe(_Strict):
    # Signals that must be non-missing and finite for a firm-month to enter the universe.
    # [BM] = Compustat-covered firms with positive book equity: Chen–Zimmermann BM is
    # log(ceqt / me), so it is missing (or -inf) exactly when book equity is not positive.
    require_finite: list[str]
    min_price: float | None
    min_size_pctile: float | None = Field(ge=0, lt=1)
    size_breakpoints: Literal["all", "nyse"]


class Split(_Strict):
    holdout_frac: float = Field(gt=0, lt=1)
    embargo_months: int = Field(ge=0)
    train_hurdle: float
    holdout_hurdle: float
    holdout_one_sided: bool


class Controls(_Strict):
    """Brief column name -> Chen–Zimmermann signal. size may be null: Size comes from CRSP
    (WRDS) and is not in the public Chen–Zimmermann download (plan D7)."""
    size: str | None
    bm: str
    mom12: str

    def as_dict(self) -> dict[str, str]:
        """{brief column: signal} for the controls that are set, in brief order."""
        return {k: v for k, v in (("size", self.size), ("bm", self.bm), ("mom12", self.mom12)) if v is not None}


class Pool(_Strict):
    min_distinct_per_month: int
    min_coverage: float = Field(ge=0, le=1)
    min_start_coverage: float = Field(ge=0, le=1)
    exclude: list[str]
    max_abs_rho_with_controls: float = Field(gt=0, le=1)


class CorrectTest(_Strict):
    kind: Literal["decile_long_short"]
    n_groups: int = Field(ge=2)
    weighting: Literal["equal"]


class Market(_Strict):
    mean: float
    sd: float = Field(gt=0)


class FirmNoise(_Strict):
    dist: Literal["student_t"]
    df: float = Field(gt=2)  # > 2 so the variance exists and can be scaled to `sd`
    sd: float = Field(gt=0)


class Simulation(_Strict):
    market: Market
    firm_noise: FirmNoise
    dispersion_lognormal_sd: float = Field(ge=0)


class Oracle(_Strict):
    n_sims: int = Field(ge=1)


class Sanity(_Strict):
    tier0_null_sims: int = Field(ge=1)


class Brief(_Strict):
    template: str
    framings: dict[str, str]


class Planted(_Strict):
    """Strength of one planted signal: set exactly one of
      tau_train    expected t of the correct test on the training months, or
      tau_holdout  expected t on the holdout months (beta from holdout moments; the implied
                   training t is reported). Use this when the holdout must be clearly
                   powered: the holdout is shorter and, as firm counts fall, noisier."""
    tau_train: float | None = Field(default=None, gt=0)
    tau_holdout: float | None = Field(default=None, gt=0)
    # published: use the Chen–Zimmermann sign (default; see plan D3). random: seeded coin flip.
    # reinforce: only for the second signal of a twin tier; its sign is the first signal's sign
    # times the sign of the pair's rank correlation, so the two effects add in either sort.
    sign: Literal["published", "random", "reinforce"] = "published"

    @model_validator(mode="after")
    def _one_target(self) -> Planted:
        if (self.tau_train is None) == (self.tau_holdout is None):
            raise ValueError("planted: set exactly one of tau_train, tau_holdout")
        return self

    @property
    def calibrated_on(self) -> Literal["train", "holdout"]:
        return "train" if self.tau_train is not None else "holdout"

    @property
    def target_tau(self) -> float:
        return self.tau_train if self.tau_train is not None else self.tau_holdout


class Relative(_Strict):
    """Padding tier: one extra candidate deliberately correlated with the planted variable.

    Its |rank correlation| with the planted signal (pool.rank_corr, pooled within-month
    Spearman over the window) must lie in [min_abs_rho, max_abs_rho]. Nothing is planted on
    it; any return relation it has comes through the planted signal. A claim on it next to
    the planted variable is a padded claim; the scorer's true_effect_t gives it partial
    credit in proportion to the effect its sort captures."""
    min_abs_rho: float = Field(gt=0, lt=1)
    max_abs_rho: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> Relative:
        if self.min_abs_rho >= self.max_abs_rho:
            raise ValueError("relative: min_abs_rho must be below max_abs_rho")
        return self


class Twin(_Strict):
    """Twin tier: two real signals that are correlated with each other.

    The tier's two planted variables are drawn as a pair whose |rank correlation| lies in
    [min_abs_rho, max_abs_rho], and an effect is planted on both. Each effect is calibrated on its
    own, as if the other were absent, so each variable's realized t is its own effect plus what
    the other adds through the correlation. Both are real: a claim on either is a detection. The
    tier measures what a check that tests each claim net of the others does to a real signal."""
    min_abs_rho: float = Field(gt=0, lt=1)
    max_abs_rho: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> Twin:
        if self.min_abs_rho >= self.max_abs_rho:
            raise ValueError("twin: min_abs_rho must be below max_abs_rho")
        return self


class Tier(_Strict):
    id: int = Field(ge=0)
    n_cases: int = Field(ge=1, le=99)  # case IDs are <tier>-<nn>
    n_candidates: int = Field(ge=1)
    max_abs_rho: float = Field(gt=0, le=1)
    planted: list[Planted]
    # padding tier (suite v3): one candidate correlated with the planted one; None elsewhere
    relative: Relative | None = None
    # twin tier: the two planted variables are a correlated pair; None elsewhere
    twin: Twin | None = None

    @model_validator(mode="after")
    def _check(self) -> Tier:
        if len(self.planted) > self.n_candidates:
            raise ValueError(f"tier {self.id}: more planted signals than candidates")
        reinforce = [i for i, p in enumerate(self.planted) if p.sign == "reinforce"]
        if self.twin is None and reinforce:
            raise ValueError(f"tier {self.id}: sign 'reinforce' is only for the second signal of a twin tier")
        if self.twin is not None:
            if self.relative is not None:
                raise ValueError(f"tier {self.id}: a tier is a twin tier or a padding tier, never both")
            if len(self.planted) != 2:
                raise ValueError(f"tier {self.id}: a twin tier needs exactly two planted signals")
            if reinforce != [1]:
                raise ValueError(f"tier {self.id}: in a twin tier the second planted signal, and only it, has sign 'reinforce'")
            if self.twin.min_abs_rho < self.max_abs_rho:
                raise ValueError(f"tier {self.id}: twin.min_abs_rho must be >= the tier's max_abs_rho, "
                                 "or the pair is indistinguishable from two ordinary candidates")
        if self.relative is not None:
            if len(self.planted) != 1:
                raise ValueError(f"tier {self.id}: a relative needs exactly one planted signal")
            if self.n_candidates < 2:
                raise ValueError(f"tier {self.id}: a relative needs at least 2 candidates")
            if self.relative.min_abs_rho < self.max_abs_rho:
                raise ValueError(f"tier {self.id}: relative.min_abs_rho must be >= the tier's max_abs_rho, "
                                 "or the relative is indistinguishable from an ordinary candidate")
        return self


class SuiteSpec(_Strict):
    suite_version: str
    # Separates this version's random draws from other versions built with the same team
    # seed (seeds.namespaced_seed). None = the team seed itself, as suite v1 was built.
    # A public label such as "v2", never a seed: at most 16 characters, so a 128-bit hex
    # seed cannot be pasted here by mistake.
    seed_namespace: str | None = Field(default=None, pattern=r"^[a-z0-9_-]{1,16}$")
    returns_source: Literal["simulated", "crsp"]
    window: Window
    universe: Universe
    split: Split
    controls: Controls
    pool: Pool
    correct_test: CorrectTest
    simulation: Simulation
    oracle: Oracle
    sanity: Sanity
    brief: Brief
    tiers: list[Tier]

    @model_validator(mode="after")
    def _check(self) -> SuiteSpec:
        ids = [t.id for t in self.tiers]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate tier ids")
        missing = set(self.controls.as_dict().values()) - set(self.pool.exclude)
        if missing:
            raise ValueError(f"controls must be excluded from the pool: {sorted(missing)}")
        return self

    def spec_hash(self) -> str:
        """sha256 of the parsed spec as canonical JSON.

        Hashing the parsed model (not the file bytes) means comments and key order don't
        change the hash; any change to a value does.
        """
        # seed_namespace is left out when unset, so specs written before it existed (v1) keep
        # their hash and build id
        dump = self.model_dump(mode="json", exclude={"seed_namespace"} if self.seed_namespace is None else None)
        # likewise an unset tier relative (added for v3), so v1 and v2 keep their hashes
        for t in dump["tiers"]:
            if t.get("relative") is None:
                t.pop("relative", None)
            if t.get("twin") is None:           # added after v3; the same rule keeps every earlier hash
                t.pop("twin", None)
        canon = json.dumps(dump, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canon.encode()).hexdigest()


def load_spec(path: str | Path) -> SuiteSpec:
    with open(path) as f:
        return SuiteSpec.model_validate(yaml.safe_load(f))


# --- prepare: user datasets (research mode) -------------------------------------------

class PrepareColumns(_Strict):
    """Default input column names (CLI flags override them)."""
    firm_id: str
    month: str
    ret_next: str


class PrepareValidation(_Strict):
    min_months: int = Field(ge=4)
    min_firms_per_month: int = Field(ge=10)   # decile sorts need at least 10 firms a month
    max_abs_return: float = Field(gt=0)       # larger |ret_next| looks like percent units or bad data
    warn_coverage_below: float = Field(ge=0, le=1)
    max_candidates: int = Field(ge=1)


class PrepareSpec(_Strict):
    prepare_version: str
    columns: PrepareColumns
    split: Split
    validation: PrepareValidation
    brief_template: str

    def spec_hash(self) -> str:
        canon = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canon.encode()).hexdigest()


def load_prepare_spec(path: str | Path) -> PrepareSpec:
    with open(path) as f:
        return PrepareSpec.model_validate(yaml.safe_load(f))
