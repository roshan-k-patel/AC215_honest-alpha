"""POST /datasets, step by step: check the CSV, store the upload under data/uploads/<sha256>/
with an upload_manifest.json that validates against schemas/upload_manifest.schema.json, run
the generator's `prepare` in-process into data/prepared/<sha256>/, and register the result
(cases, datasets, families) through the registry.

A bad upload stops before anything is registered. The API's own checks (the required columns,
numeric predictors) run first so a wrong file fails fast; `prepare` then collects every other
problem and raises DatasetError with the full list. The response is 422 with that list, and
the upload folder is removed so a corrected re-upload starts clean.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import io
import json
import logging
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

import jsonschema
import pandas as pd
import yaml
from generator.config import load_prepare_spec
from generator.prepare import DatasetError, load_upload, parse_month, prepare

from .config import Settings
from .db import CaseRow, DatasetRow, FamilyRow, Registry, family_id_for

log = logging.getLogger("api.uploads")

DATA_FILE = "data.csv"
DICTIONARY_FILE = "dictionary.csv"
HYPOTHESES_FILE = "hypotheses.yaml"
MANIFEST_FILE = "upload_manifest.json"


class UploadError(Exception):
    """The upload cannot be accepted; `problems` lists every reason found."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


class UploadConflict(UploadError):
    """The CSV already has a preparation with different research inputs."""
    def __init__(self, digest: str, changed: list[str]):
        super().__init__(["This CSV is already prepared with different " + ", ".join(changed) +
                          ". The saved preparation has not been changed. Open the existing dataset to review its inputs."])
        self.dataset_hash = digest


@dataclass
class Upload:
    data: bytes
    dictionary: bytes | None = None
    hypotheses: bytes | None = None
    uploaded_by: str | None = None
    firm_col: str | None = None          # the firm id column when it is not the spec default
    month_col: str | None = None
    return_col: str | None = None


# ---- the standard bundle: one zip in place of the three separate files
# panel.csv is required; dictionary.csv and hypotheses.yaml are optional. The names are fixed, so a
# bundle made by one person uploads the same way for another. Files may sit at the top of the zip
# or inside one folder. Anything else in the zip (a README, macOS metadata) is ignored.
BUNDLE_DATA = "panel.csv"
BUNDLE_DICTIONARY = "dictionary.csv"
BUNDLE_HYPOTHESES = ("hypotheses.yaml", "hypotheses.yml", "hypotheses.json")
BUNDLE_MAX_MEMBERS = 50
BUNDLE_MAX_BYTES = 256 * 1024 * 1024          # of unpacked data, across the files that are read


def is_zip(blob: bytes) -> bool:
    return blob[:4] == b"PK\x03\x04"


def unpack_bundle(blob: bytes) -> dict:
    """The files of a standard bundle, read in memory: {"data": ..., "dictionary": ..., "hypotheses": ...}.
    Nothing is written to disk, so a member's path cannot reach outside the upload. The unpacked size
    is checked from the zip's own listing before any member is read."""
    import zipfile

    try:
        z = zipfile.ZipFile(io.BytesIO(blob))
    except zipfile.BadZipFile:
        raise UploadError(["The zip file cannot be read."]) from None
    members = [m for m in z.infolist() if not m.is_dir() and not m.filename.startswith("__MACOSX/")
               and not Path(m.filename).name.startswith(".")]
    if len(members) > BUNDLE_MAX_MEMBERS:
        raise UploadError([f"The zip holds {len(members)} files. A bundle holds at most {BUNDLE_MAX_MEMBERS}."])
    if any(m.flag_bits & 0x1 for m in members):
        raise UploadError(["The zip is password-protected. Upload it without a password."])
    depth = {len(Path(m.filename).parts) for m in members}
    by_name: dict[str, list] = {}
    for m in members:
        if len(Path(m.filename).parts) == min(depth, default=1):      # the top level, or the one folder everything sits in
            by_name.setdefault(Path(m.filename).name.lower(), []).append(m)
    wanted = {"data": [BUNDLE_DATA], "dictionary": [BUNDLE_DICTIONARY], "hypotheses": list(BUNDLE_HYPOTHESES)}
    picked = {}
    for role, names in wanted.items():
        found = [m for n in names for m in by_name.get(n, [])]
        if len(found) > 1:
            raise UploadError([f"The zip holds more than one file for the {role}: {', '.join(m.filename for m in found)}."])
        if found:
            picked[role] = found[0]
    if "data" not in picked:
        raise UploadError([f"The zip has no {BUNDLE_DATA}. A bundle holds {BUNDLE_DATA}, and optionally "
                           f"{BUNDLE_DICTIONARY} and {BUNDLE_HYPOTHESES[0]}."])
    if sum(m.file_size for m in picked.values()) > BUNDLE_MAX_BYTES:
        raise UploadError([f"The zip unpacks to more than {BUNDLE_MAX_BYTES // (1024 * 1024)} MB."])
    return {role: z.read(m) for role, m in picked.items()}


# accepted names for a column when the spec default is absent and the form names none
COMMON_NAMES = {
    "firm_id": ("permno", "firm", "firm_id", "firmid", "id", "ticker", "gvkey", "cusip", "security_id", "stock"),
    "month": ("month", "date", "yyyymm", "period"),
    "ret_next": ("ret_next", "ret_fwd", "next_return", "return_next", "fwd_ret"),
}


class UploadService:
    def __init__(self, settings: Settings, registry: Registry):
        self.s, self.db = settings, registry
        self.spec = load_prepare_spec(settings.specs_dir / settings.prepare_spec)
        # the spec names the template relative to the repo root; the service sees only specs/
        self.template = (settings.specs_dir / Path(self.spec.brief_template).name).read_text()
        self.claim_schema = json.loads((settings.schemas_dir / "claim.schema.json").read_text())
        self.manifest_schema = json.loads((settings.schemas_dir / "upload_manifest.schema.json").read_text())

    # ---- the whole step -----------------------------------------------------------------
    def ingest(self, up: Upload) -> dict:
        digest = hashlib.sha256(up.data).hexdigest()
        # Replicas share a POSIX volume. Serialize preparation for this exact CSV:
        # a second request must never delete another request's partial output.
        locks = self.s.data_dir / "upload-locks"
        locks.mkdir(parents=True, exist_ok=True)
        with (locks / digest).open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return self._ingest_locked(up, digest)

    def _ingest_locked(self, up: Upload, digest: str) -> dict:
        upload_dir = self.s.uploads_dir / digest
        prepared_dir = self.s.prepared_dir / digest
        if (upload_dir / MANIFEST_FILE).exists() and (prepared_dir / "prepare_manifest.json").exists():
            manifest = json.loads((upload_dir / MANIFEST_FILE).read_text())
            prepared = json.loads((prepared_dir / "prepare_manifest.json").read_text())
            # CSV identity alone does not establish that its research inputs match.
            # Preserve the original preparation instead of silently ignoring new inputs.
            _, cols = self._check_csv(up.data, up)
            submitted_cols = {"return" if role == "ret_next" else role: name for role, name in cols.items()}
            # a manifest written before column roles were recorded has no "columns": the mapping
            # then cannot be compared, and its absence is not a reason to refuse the re-upload
            original_cols = {c["type"]: c["name"] for c in manifest.get("columns") or []
                             if c.get("type") in {"firm_id", "month", "return"}}
            dictionary = upload_dir / DICTIONARY_FILE
            hypotheses = upload_dir / HYPOTHESES_FILE
            changed = []
            if (up.dictionary or b"") != (dictionary.read_bytes() if dictionary.exists() else b""):
                changed.append("dictionary files")
            if (self._check_hypotheses(up.hypotheses) or []) != (
                    self._check_hypotheses(hypotheses.read_bytes()) if hypotheses.exists() else []):
                changed.append("hypotheses")
            if original_cols and submitted_cols != original_cols:
                changed.append("column mappings")
            if changed:
                raise UploadConflict(digest, changed)
            self._register(digest, manifest, prepared)
            return self._response(digest, manifest, prepared, existing=True)

        frame, cols = self._check_csv(up.data, up)
        hyps = self._check_hypotheses(up.hypotheses)
        manifest = self._manifest(digest, frame, up, cols)
        try:
            jsonschema.validate(manifest, self.manifest_schema)
        except jsonschema.ValidationError as e:
            raise UploadError([f"upload manifest: {e.message}"]) from None

        shutil.rmtree(upload_dir, ignore_errors=True)
        shutil.rmtree(prepared_dir, ignore_errors=True)
        upload_dir.mkdir(parents=True)
        (upload_dir / DATA_FILE).write_bytes(up.data)
        if up.dictionary:
            (upload_dir / DICTIONARY_FILE).write_bytes(up.dictionary)
        if hyps is not None:
            (upload_dir / HYPOTHESES_FILE).write_text(yaml.safe_dump(hyps, sort_keys=False))
        (upload_dir / MANIFEST_FILE).write_text(json.dumps(manifest, indent=1))

        try:
            loaded = load_upload(upload_dir)
            prepared = prepare(loaded["data"], prepared_dir, self.spec, self.template, self.claim_schema,
                               loaded["dictionary"], loaded["hypotheses"], columns=cols, upload=loaded["upload"])
        except DatasetError as e:
            shutil.rmtree(upload_dir, ignore_errors=True)
            shutil.rmtree(prepared_dir, ignore_errors=True)
            raise UploadError(problems_of(e)) from None
        except Exception:
            shutil.rmtree(upload_dir, ignore_errors=True)
            shutil.rmtree(prepared_dir, ignore_errors=True)
            raise
        self._register(digest, manifest, prepared)
        log.info("ingested %s -> %s (%s)", digest[:12], prepared["dataset_id"], prepared["return_panel_id"])
        return self._response(digest, manifest, prepared, existing=False)

    # ---- checks before storing ------------------------------------------------------------
    def _check_csv(self, data: bytes, up: Upload) -> tuple[pd.DataFrame, dict[str, str]]:
        problems: list[str] = []
        if not data.strip():
            raise UploadError(["data file is empty"])
        try:
            frame = pd.read_csv(io.BytesIO(data))
        except Exception as e:  # noqa: BLE001
            raise UploadError([f"data file is not a readable CSV: {type(e).__name__}: {str(e)[:200]}"]) from None
        cols = self._resolve_columns(frame, up)
        missing = [role for role, name in cols.items() if name is None or name not in frame.columns]
        if missing:
            defaults = self.spec.columns.model_dump()
            problems.append(f"missing required columns {missing} (need a firm id column such as '{defaults['firm_id']}', "
                            f"'{defaults['month']}' and '{defaults['ret_next']}'; have {list(frame.columns)[:20]})")
            raise UploadError(problems)
        predictors = [c for c in frame.columns if c not in cols.values()]
        if not predictors:
            problems.append("no predictor columns besides the firm id, month and ret_next")
        non_numeric = [c for c in predictors if not pd.api.types.is_numeric_dtype(frame[c])]
        if non_numeric:
            problems.append(f"predictors must be numeric; non-numeric columns: {non_numeric}")
        if not pd.api.types.is_numeric_dtype(frame[cols["ret_next"]]):
            problems.append(f"'{cols['ret_next']}' must be numeric (a decimal return, 0.05 = 5%)")
        if len(frame) == 0:
            problems.append("data file has a header and no rows")
        if problems:
            raise UploadError(problems)
        return frame, cols

    def _resolve_columns(self, frame: pd.DataFrame, up: Upload) -> dict[str, str | None]:
        """Which columns play firm id, month and ret_next: the form's names first, then the spec
        defaults, then a common name, then (firm id only) the single non-numeric column left."""
        defaults = self.spec.columns.model_dump()
        asked = {"firm_id": up.firm_col, "month": up.month_col, "ret_next": up.return_col}
        lower = {str(c).lower(): c for c in frame.columns}
        cols: dict[str, str | None] = {}
        for role in ("firm_id", "month", "ret_next"):
            if asked[role]:
                cols[role] = asked[role]
            elif defaults[role] in frame.columns:
                cols[role] = defaults[role]
            else:
                cols[role] = next((lower[n] for n in COMMON_NAMES[role] if n in lower), None)
        if cols["firm_id"] is None:
            taken = {cols["month"], cols["ret_next"]}
            text = [c for c in frame.columns if c not in taken and not pd.api.types.is_numeric_dtype(frame[c])]
            if len(text) == 1:
                cols["firm_id"] = text[0]
        return cols

    @staticmethod
    def _check_hypotheses(raw: bytes | None) -> list | None:
        if raw is None or not raw.strip():
            return None
        try:
            parsed = yaml.safe_load(raw)  # YAML reads JSON too
        except yaml.YAMLError as e:
            raise UploadError([f"hypotheses file is not valid YAML or JSON: {str(e)[:200]}"]) from None
        items = parsed.get("hypotheses", parsed) if isinstance(parsed, dict) else parsed
        if not isinstance(items, list):
            raise UploadError(["hypotheses file: expected a list of {variable, direction, rationale}"])
        return items

    def _manifest(self, digest: str, frame: pd.DataFrame, up: Upload, cols: dict[str, str]) -> dict:
        role = {cols["firm_id"]: "firm_id", cols["month"]: "month", cols["ret_next"]: "return"}
        columns = [{"name": str(c), "type": role.get(c, "predictor" if pd.api.types.is_numeric_dtype(frame[c]) else "other"),
                    "dtype": str(frame[c].dtype)} for c in frame.columns]
        months = parse_month(frame[cols["month"]]).dropna()
        manifest = {
            "dataset_hash": digest,
            "file": DATA_FILE,
            "team_id": self.s.team_id,
            "columns": columns,
            "rows": int(len(frame)),
            "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        if len(months):
            manifest["months"] = {"start": int(months.min()), "end": int(months.max())}
        if up.uploaded_by:
            manifest["uploaded_by"] = up.uploaded_by
        return manifest

    # ---- after prepare --------------------------------------------------------------------
    def _register(self, digest: str, manifest: dict, prepared: dict) -> None:
        rp = prepared["return_panel_id"]
        case = CaseRow(case_id=prepared["dataset_id"], dataset_kind="user",
                       dataset_fingerprint=prepared["dataset_fingerprint"], return_panel_id=rp)
        dataset = DatasetRow(dataset_hash=digest, team_id=self.s.team_id, return_panel_id=rp, case_id=case.case_id,
                             manifest=manifest, prepare_manifest=prepared, uploaded_at=manifest.get("uploaded_at"))
        family = FamilyRow(family_id=family_id_for(rp, self.s.team_id), kind="research", return_panel_id=rp,
                           team_id=self.s.team_id)
        self.db.register_dataset(case, dataset, family)

    def _response(self, digest: str, manifest: dict, prepared: dict, existing: bool) -> dict:
        return {
            "dataset_hash": digest,
            "dataset_id": prepared["dataset_id"],
            "dataset_fingerprint": prepared["dataset_fingerprint"],
            "return_panel_id": prepared["return_panel_id"],
            "case_id": prepared["dataset_id"],
            "family_id": family_id_for(prepared["return_panel_id"], self.s.team_id),
            "existing": existing,
            "upload_dir": str(self.s.uploads_dir / digest),
            "prepared_dir": str(self.s.prepared_dir / digest),
            "upload_manifest": manifest,
            "prepare_manifest": prepared,
        }


_LEAD = re.compile(r"^.*?\d+ problem\(s\):\s*", re.S)


def problems_of(e: DatasetError) -> list[str]:
    """DatasetError's message is '<file>: N problem(s):\\n- a\\n- b' from prepare, or one line from
    load_upload. Either way, a list of problems."""
    msg = str(e)
    if "problem(s):" not in msg:
        return [msg]
    body = _LEAD.sub("", msg, count=1)
    return [p.strip() for p in body.removeprefix("- ").split("\n- ") if p.strip()]
