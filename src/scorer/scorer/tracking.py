"""Experiment tracking in Weights & Biases: one W&B run per comparability key (scorecard) and one
per paired comparison (compare).

Settings come from the environment (.env, git-ignored; template .env.example):
    WANDB_PROJECT   project name (required)
    WANDB_ENTITY    team or user (optional; W&B's default entity when unset)
    WANDB_MODE      online | offline | disabled (default online); --wandb-offline forces offline
    WANDB_DIR       where W&B writes its local files (default: data/wandb, git-ignored)
The API key is never in the repository: WANDB_API_KEY from the environment, else the
WANDB_API_KEY line of the team secrets file, ../secrets/honest-alpha.env one level above the repo
(/secrets/honest-alpha.env in a container). Offline mode needs no key; sync later with
`wandb sync <WANDB_DIR>/wandb/offline-run-*`.

What is logged: the comparability key, the suite build id, rates and intervals per tier, padded-
claim counts, and per-case outcome counts keyed by OPAQUE case id. Never planted variable names,
real signal names, human case ids (which encode the tier) or anything else from an answer key:
`assert_safe` checks every payload before it leaves the process and refuses to log otherwise.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from . import SCORER_VERSION
from .scorecard import claimed_relative, is_padded

REPO = Path(__file__).resolve().parents[3]
SECRET_FILES = (REPO.parent / "secrets" / "honest-alpha.env", Path("/secrets/honest-alpha.env"))
SETTINGS = ("WANDB_PROJECT", "WANDB_ENTITY", "WANDB_MODE", "WANDB_DIR")

# Patterns that must never appear in anything logged: V-labels (which variable was planted is the
# answer key), human case ids such as "1-03" (they encode the tier), and answer-key field names.
_FORBIDDEN_PATTERNS = (r"\bV\d+\b", r"(?<![\w-])\d{1,2}-\d{2}(?![\w-])", r"answer_key", r"\bplanted_variable\b",
                       r"\bcase_seed\b")


class UnsafePayload(ValueError):
    """Something from an answer key was about to be logged."""


@dataclass(frozen=True)
class Settings:
    project: str
    entity: str | None
    mode: str
    dir: str | None


def _read_env_file(path: Path) -> dict[str, str]:
    out = {}
    if path.is_file():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def load_settings(offline: bool = False, env: dict | None = None, dotenv: Path | None = None) -> Settings:
    """WANDB_* settings from the environment, falling back to the repo's .env (settings only)."""
    env = dict(os.environ if env is None else env)
    file = _read_env_file(dotenv if dotenv is not None else REPO / ".env")
    get = lambda k: env.get(k) or file.get(k) or None  # noqa: E731
    project = get("WANDB_PROJECT")
    if not project:
        raise RuntimeError("WANDB_PROJECT is not set: add it to .env (see .env.example)")
    mode = "offline" if offline else (get("WANDB_MODE") or "online")
    if mode not in ("online", "offline", "disabled"):
        raise RuntimeError(f"WANDB_MODE must be online, offline or disabled, not {mode!r}")
    # default: data/wandb in the repo (git-ignored with the rest of data/), not ./wandb wherever we run
    default_dir = str(REPO / "data" / "wandb") if (REPO / "data").is_dir() else None
    wdir = get("WANDB_DIR") or default_dir
    if wdir:
        Path(wdir).mkdir(parents=True, exist_ok=True)
    return Settings(project=project, entity=get("WANDB_ENTITY"), mode=mode, dir=wdir)


def load_api_key(env: dict | None = None, secret_files: tuple[Path, ...] = SECRET_FILES) -> str | None:
    env = os.environ if env is None else env
    if env.get("WANDB_API_KEY"):
        return env["WANDB_API_KEY"]
    for f in secret_files:
        key = _read_env_file(f).get("WANDB_API_KEY")
        if key:
            return key
    return None


def _wandb():
    """Imported lazily: wandb is an optional extra (`uv sync --extra wandb`), and tests mock this."""
    try:
        import wandb
    except ImportError as e:  # pragma: no cover - depends on the environment
        raise RuntimeError("wandb is not installed: run `uv sync --extra wandb` in src/scorer") from e
    return wandb


def forbidden_strings(keys: list[dict]) -> list[str]:
    """Literal strings from the answer keys that must not be logged: real signal names, human case
    ids and case seeds."""
    out = set()
    for k in keys:
        out.update(str(s) for s in (k.get("candidates") or {}).values())
        out.update(str(p.get("signal")) for p in k.get("planted") or [] if p.get("signal"))
        out.update(str(r.get("signal")) for r in k.get("relatives") or [] if r.get("signal"))
        if k.get("case_id"):
            out.add(str(k["case_id"]))
        if k.get("case_seed"):
            out.add(str(k["case_seed"])[:16])
    return sorted(out)


def assert_safe(payload, forbidden: list[str] = ()) -> None:
    text = json.dumps(payload, default=str)
    hits = [p for p in _FORBIDDEN_PATTERNS if re.search(p, text)]
    hits += [s for s in forbidden if re.search(rf"(?<![\w-]){re.escape(s)}(?![\w-])", text)]
    if hits:
        raise UnsafePayload(f"refusing to log answer-key material (matched {len(hits)} pattern(s))")


def _tier_metrics(prefix: str, row: dict) -> dict:
    m = {}
    for name, v in row.items():
        if isinstance(v, list) and len(v) == 2:            # an interval
            base = name.replace("_ci95", "")
            m[f"{prefix}/{base}_ci95_lo"], m[f"{prefix}/{base}_ci95_hi"] = v
        elif isinstance(v, (int, float)) or v is None:
            m[f"{prefix}/{name}"] = v
    return m


def case_rows(outcomes: list[dict]) -> tuple[list[str], list[list]]:
    """Per-case outcome counts, by opaque case id only (no tier column: with the opaque id it
    would give back the human id)."""
    cols = ["case_id", "valid_claim", "n_claimed", "detections", "misses", "false_claims", "wrong_sign", "padded",
            "relative_claimed"]
    rows = []
    for o in sorted(outcomes, key=lambda o: (o["case_id"], str(o.get("run_id")))):
        per = o["per_candidate"]
        rows.append([o["case_id"], bool(o["valid_claim"]), sum(e["claimed"] for e in per), o["detections"],
                     sum(e["outcome"] == "miss" for e in per), o["false_claims"], sum(e.get("wrong_sign", False) for e in per),
                     is_padded(o), claimed_relative(o)])
    return cols, rows


def _init(wb, settings: Settings, api_key: str | None, **kw):
    if settings.mode == "online":
        if not api_key:
            raise RuntimeError("no W&B API key: set WANDB_API_KEY in ../secrets/honest-alpha.env, or use --wandb-offline")
        os.environ["WANDB_API_KEY"] = api_key   # process-local; never written or logged
    return wb.init(project=settings.project, entity=settings.entity, mode=settings.mode, dir=settings.dir,
                   reinit="finish_previous", **kw)


def log_scorecards(cards: list[dict], outcomes_by_key: dict[str, list[dict]], forbidden: list[str],
                   settings: Settings, api_key: str | None = None) -> list[str]:
    """One W&B run per comparability key. Returns the W&B run ids."""
    wb = _wandb()
    ids = []
    for card in cards:
        kid = card["key_id"]
        config = {**card["key"], "key_id": kid, "scorer_version": SCORER_VERSION, "n_runs": card["n_runs"]}
        summary = {}
        for tier, row in card["tiers"].items():
            summary.update(_tier_metrics(f"tier{tier}", row))
        cols, rows = case_rows(outcomes_by_key.get(kid, []))
        assert_safe({"config": config, "summary": summary, "rows": rows}, forbidden)
        run = _init(wb, settings, api_key, job_type="scorecard", name=f"scorecard-{kid}",
                    group=str(card["key"].get("suite_build_id")), config=config)
        run.summary.update(summary)
        run.log({"case_outcomes": wb.Table(columns=cols, data=rows)})
        ids.append(run.id)
        run.finish()
    return ids


def log_comparison(result: dict, forbidden: list[str], settings: Settings, api_key: str | None = None) -> str:
    wb = _wandb()
    b, v = result["baseline"], result["variant"]
    config = {"baseline_key_id": b["key_id"], "variant_key_id": v["key_id"],
              **{f"baseline.{k}": x for k, x in b["key"].items()}, **{f"variant.{k}": x for k, x in v["key"].items()},
              "n_variants_vs_baseline": result["n_variants_vs_baseline"], "n_shared_cases": result["n_shared_cases"],
              "scorer_version": SCORER_VERSION}
    summary, rows = {}, []
    cols = ["tier", "metric", "n_pairs", "baseline_rate", "variant_rate", "difference", "diff_ci95_lo", "diff_ci95_hi",
            "variant_only", "baseline_only", "mcnemar_p", "mcnemar_p_bonferroni"]
    for tier, metrics in result["tiers"].items():
        for metric, r in metrics.items():
            ci = r["difference_ci95"] or [None, None]
            rows.append([tier, metric, r["n_pairs"], r["baseline_rate"], r["variant_rate"], r["difference"], ci[0], ci[1],
                         r["variant_only"], r["baseline_only"], r["mcnemar_p"], r["mcnemar_p_bonferroni"]])
            for name in ("n_pairs", "baseline_rate", "variant_rate", "difference", "mcnemar_p", "mcnemar_p_bonferroni"):
                summary[f"tier{tier}/{metric}/{name}"] = r[name]
            summary[f"tier{tier}/{metric}/difference_ci95_lo"], summary[f"tier{tier}/{metric}/difference_ci95_hi"] = ci
    assert_safe({"config": config, "summary": summary, "rows": rows}, forbidden)
    run = _init(wb, settings, api_key, job_type="compare", name=f"compare-{b['key_id']}-vs-{v['key_id']}",
                group=str(b["key"].get("suite_build_id")), config=config)
    run.summary.update(summary)
    run.log({"paired_comparison": wb.Table(columns=cols, data=rows)})
    rid = run.id
    run.finish()
    return rid
