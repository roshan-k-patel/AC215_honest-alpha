"""Settings from the environment. Every path the service reads or writes is named here."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path                        # uploads/, prepared/ and runs/ live under it
    specs_dir: Path                       # specs/ (prepare_v1.yaml, brief_template_user.md)
    schemas_dir: Path                     # schemas/ (upload_manifest.schema.json, claim.schema.json)
    database_url: str | None              # postgres URL for the application role; None -> memory registry (tests only)
    team_id: str                          # research-mode family = return_panel_id | team_id
    git_commit: str | None = None
    prepare_spec: str = "prepare_v1.yaml"
    llm_api_key: str | None = None          # for embeddings (retrieval over the run log); the same key as the model runs
    llm_base_url: str | None = None
    embed_model: str = "text-embedding-3-small"
    llm_model: str | None = None            # shown on the page; the baseline reads the same variable
    reasoning_effort: str | None = None
    # Without Postgres the registry and the search index live in memory. With this on, both are
    # rebuilt from the files under data_dir at start (api/restore.py), so a restart loses nothing.
    restore_from_disk: bool = False
    seed_runs_dir: Path | None = None       # recorded runs copied into runs/ once, when runs/ is empty
    restore_refresh_seconds: float = 15.0   # how often a dataset listing rescans the disk (several instances)
    runs_dir_override: Path | None = None  # RUNS_DIR: read runs from this folder in place of data_dir/runs (a read-only set baked into an image)
    restore_index_dir: Path | None = None  # RESTORE_INDEX_DIR: at start, index only the runs under this folder (default: every run in runs_dir)

    holdout_enabled: bool = False
    queue_enabled: bool = False
    sample_dir: Path | None = None
    demo_mode: bool = True
    max_pending_runs: int = 10
    max_total_runs: int = 0                # zero disables the lifetime cap
    write_access_token: str | None = None # optional operator credential; never returned to clients

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def prepared_dir(self) -> Path:
        return self.data_dir / "prepared"

    @property
    def runs_dir(self) -> Path:
        return self.runs_dir_override or self.data_dir / "runs"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            write_access_token=os.environ.get("WRITE_ACCESS_TOKEN") or None,
            max_pending_runs=int(os.environ.get("MAX_PENDING_RUNS", "10")),
            max_total_runs=int(os.environ.get("MAX_TOTAL_RUNS", "0")),
            holdout_enabled=os.environ.get("ENABLE_HOLDOUT") == "1",
            queue_enabled=os.environ.get("ENABLE_RUN_QUEUE") == "1",
            sample_dir=Path(os.environ["SAMPLE_DIR"]) if os.environ.get("SAMPLE_DIR") else None,
            demo_mode=os.environ.get("HARNESS_DEMO", "1") == "1",
            data_dir=Path(os.environ.get("DATA_DIR", "/data")),
            specs_dir=Path(os.environ.get("SPECS_DIR", "/specs")),
            schemas_dir=Path(os.environ.get("SCHEMAS_DIR", "/schemas")),
            database_url=os.environ.get("DATABASE_URL") or None,
            team_id=os.environ.get("TEAM_ID", "team-honest-alpha"),
            git_commit=os.environ.get("GIT_COMMIT") or None,
            llm_api_key=os.environ.get("LLM_API_KEY") or None,
            llm_base_url=os.environ.get("LLM_BASE_URL") or None,
            embed_model=os.environ.get("EMBED_MODEL") or "text-embedding-3-small",
            llm_model=os.environ.get("LLM_MODEL") or None,
            reasoning_effort=os.environ.get("LLM_REASONING_EFFORT") or None,
            restore_from_disk=(os.environ.get("RESTORE_FROM_DISK") or "").strip().lower() in ("1", "true", "yes"),
            seed_runs_dir=Path(os.environ["SEED_RUNS_DIR"]) if os.environ.get("SEED_RUNS_DIR") else None,
            restore_refresh_seconds=float(os.environ.get("RESTORE_REFRESH_SECONDS") or 15.0),
            runs_dir_override=Path(os.environ["RUNS_DIR"]) if os.environ.get("RUNS_DIR") else None,
            restore_index_dir=Path(os.environ["RESTORE_INDEX_DIR"]) if os.environ.get("RESTORE_INDEX_DIR") else None,
        )
