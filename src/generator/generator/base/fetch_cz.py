"""Download the public Chen–Zimmermann release into data/raw/cz/.

Files are fetched by Google Drive file ID (resolved from the 2025.10 release folder on
16 Oct 2026), not through the openassetpricing package: its bulk download always opens a
WRDS connection, and its Drive links ('uc?id=') no longer work. Drive rate-limits these
popular files ("Quota exceeded"); if that happens, download the two files in a browser
and run `generator fetch-cz --from-dir <folder>`.

The bulk file is SIGNED (each predictor multiplied by its published sign so that high
values predict high returns) and has no Price, Size or STreversal (CRSP-only, need WRDS).
build_panel.py un-signs it.
"""

from __future__ import annotations

import logging
import shutil
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from ..io import sha256_file, write_json

log = logging.getLogger(__name__)

CZ_RELEASE = "2025.10"
CZ_FILES = {  # name -> Google Drive file ID
    "SignalDoc.csv": "1rdi0jTPSA6xtn6TpQAMT5WyEczQ1gK59",
    "signed_predictors_dl_wide.zip": "1avFIMjz_7LoF3p3nO26eqLW5KdRTOdhW",
}
DRIVE_URL = "https://drive.usercontent.google.com/download?id={id}&export=download&confirm=t"


class DriveQuotaError(RuntimeError):
    pass


def _download(file_id: str, dest: Path) -> None:
    with urllib.request.urlopen(DRIVE_URL.format(id=file_id), timeout=60) as r:
        if r.headers.get_content_type() == "text/html":  # Drive's error/quota page, not the file
            page = r.read(4096).decode(errors="replace")
            reason = "quota exceeded" if "Quota exceeded" in page else "an HTML page instead of the file"
            raise DriveQuotaError(
                f"Google Drive returned {reason} for {dest.name}. Download it in a browser from "
                f"https://drive.google.com/file/d/{file_id} and run `generator fetch-cz --from-dir <folder>`.")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, length=1 << 22)
    tmp.rename(dest)


def validate_raw(out: Path) -> None:
    doc = pd.read_csv(out / "SignalDoc.csv", nrows=5)
    missing = {"Acronym", "Sign", "LongDescription"} - set(doc.columns)
    if missing:
        raise ValueError(f"SignalDoc.csv lacks columns {sorted(missing)}")
    with zipfile.ZipFile(out / "signed_predictors_dl_wide.zip") as z:
        csvs = [n for n in z.namelist() if n.endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"expected one CSV in the zip, found {csvs}")


def fetch_cz(out_dir: str | Path, from_dir: str | Path | None = None) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, file_id in CZ_FILES.items():
        dest = out / name
        if from_dir is not None:
            shutil.copyfile(Path(from_dir) / name, dest)
            log.info("copied %s from %s", name, from_dir)
        else:
            log.info("downloading %s (Drive id %s)", name, file_id)
            _download(file_id, dest)
    validate_raw(out)
    write_json({"release": CZ_RELEASE, "source": "manual" if from_dir else "google_drive",
                "files": {n: {"drive_id": i, "sha256": sha256_file(out / n)} for n, i in CZ_FILES.items()}},
               out / "cz_meta.json")
    log.info("Chen–Zimmermann %s raw files in %s", CZ_RELEASE, out)
