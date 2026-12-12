"""Settings from the environment. Parameters of the counting rule are named here and nowhere
else (docs/test-interface-proposal.md, "What is counted")."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    case_roots: tuple[Path, ...]          # directories holding <case_id>/case.json; searched in order
    schemas_dir: Path                     # schemas/ (spec.schema.json, result.schema.json)
    database_url: str | None              # postgres URL for the application role; None -> memory log (tests only)
    team_id: str                          # research-mode family = return_panel_id | team_id
    alpha: float = 0.05                   # family-wise error rate the hurdle protects
    two_sided: bool = True                # decisions 1 (21 Oct)
    holdout_cap: int = 3                  # holdout looks per family (decisions 3)
    max_looks_per_run: int = 20           # the per-case cap in the evaluation note
    min_groups: int = 2
    min_months: int = 2                   # a t-statistic needs at least two monthly spreads
    max_groups: int = 20
    suite_version: str | None = None
    # The MCP address (/mcp). Off unless one of these is set: a token every request must carry,
    # or mcp_open for a service that only this machine and the private network can reach.
    mcp_token: str | None = field(default=None, repr=False)   # never printed with the settings
    mcp_open: bool = False
    mcp_only: bool = False                # serve /mcp and /health only: an instance for outside agents
    code_commit: str | None = None
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Settings":
        roots = tuple(Path(p) for p in os.environ.get("CASE_ROOTS", "/cases:/prepared").split(":") if p)
        return cls(
            case_roots=roots,
            schemas_dir=Path(os.environ.get("SCHEMAS_DIR", "/schemas")),
            database_url=os.environ.get("DATABASE_URL") or None,
            team_id=os.environ.get("TEAM_ID", "team-honest-alpha"),
            alpha=float(os.environ.get("TI_ALPHA", "0.05")),
            holdout_cap=int(os.environ.get("TI_HOLDOUT_CAP", "3")),
            max_looks_per_run=int(os.environ.get("TI_MAX_LOOKS_PER_RUN", "20")),
            code_commit=os.environ.get("GIT_COMMIT") or None,
            mcp_token=os.environ.get("TI_MCP_TOKEN") or None,
            mcp_open=os.environ.get("TI_MCP_OPEN", "") == "1",
            mcp_only=os.environ.get("TI_MCP_ONLY", "") == "1",
        )
