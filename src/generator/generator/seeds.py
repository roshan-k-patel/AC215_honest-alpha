"""Seeds: one secret suite seed; everything else is derived from it by sha256.

- The suite seed is secret (plan D2): with it and the public generator code anyone could
  rebuild the answer keys. It comes from $GENERATOR_SUITE_SEED or a file in the team's
  secrets/ folder, which sits one level ABOVE the repository (team rule 4) and is mounted
  read-only at /secrets in containers. It
  must be >= 128 bits, so the sha256 recorded in the manifest cannot be inverted by trying
  candidate seeds.
- Never use Python's built-in hash(): it is salted per process, so seeds would change
  between runs.
- Each case gets independent named streams (draw, sign, shuffle, oracle, ...). Streams are
  derived from their names, not spawned in order, so adding a stream or changing how many
  numbers one stream consumes (e.g. oracle n_sims) never changes the others.
"""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Mapping
from pathlib import Path

import numpy as np

SEED_ENV = "GENERATOR_SUITE_SEED"
SEED_FILE_ENV = "GENERATOR_SUITE_SEED_FILE"
# In the container: /secrets/suite_seed. On the host (run from the repo root): ../secrets/suite_seed.
DEFAULT_SEED_FILES = (Path("/secrets/suite_seed"), Path("../secrets/suite_seed"))
MIN_SEED_HEX_CHARS = 32  # 128 bits

STREAMS = ("draw", "sign", "shuffle", "oracle", "sanity_null", "simulate")

_HEX = re.compile(r"^[0-9a-f]+$")


def validate_suite_seed(seed: str) -> str:
    seed = seed.strip().lower()
    if not _HEX.match(seed) or len(seed) < MIN_SEED_HEX_CHARS:
        raise ValueError(
            f"suite seed must be >= {MIN_SEED_HEX_CHARS} hex characters; generate one with "
            "`python3 -c 'import secrets; print(secrets.token_hex(16))' > ../secrets/suite_seed` (from the repo root)"
        )
    return seed


def load_suite_seed(env: Mapping[str, str] | None = None) -> str:
    """Seed from $GENERATOR_SUITE_SEED, else the file at $GENERATOR_SUITE_SEED_FILE
    (default /secrets/suite_seed, then ../secrets/suite_seed)."""
    env = os.environ if env is None else env
    if env.get(SEED_ENV):
        return validate_suite_seed(env[SEED_ENV])
    candidates = [Path(env[SEED_FILE_ENV])] if env.get(SEED_FILE_ENV) else list(DEFAULT_SEED_FILES)
    for path in candidates:
        if path.is_file():
            return validate_suite_seed(path.read_text())
    raise FileNotFoundError(f"no suite seed: set ${SEED_ENV} or create one of {[str(p) for p in candidates]}")


def _sha256(*parts: str) -> bytes:
    return hashlib.sha256(":".join(parts).encode()).digest()


def seed_hash(suite_seed: str) -> str:
    """What the manifest records instead of the seed."""
    return hashlib.sha256(suite_seed.encode()).hexdigest()


def namespaced_seed(suite_seed: str, namespace: str | None) -> str:
    """The seed one suite version builds from: the team seed itself (namespace None, as in
    suite v1), else sha256(team seed : namespace) as 64 hex characters.

    Case seeds are hash(seed, case_id), so without a namespace two suite versions sharing
    the team seed would build identical cases under the same case IDs ("1-01" in v1 and in
    v2), and anything learned about a v1 case would carry over to v2."""
    if namespace is None:
        return suite_seed
    return _sha256(suite_seed, "suite", namespace).hex()


def case_seed(suite_seed: str, case_id: str) -> int:
    """256-bit integer seed for one case (spec: seed per case = hash(suite seed, case_id))."""
    return int.from_bytes(_sha256(suite_seed, case_id), "big")


def rng(suite_seed: str, case_id: str, stream: str) -> np.random.Generator:
    """Independent generator for one named stream of one case."""
    if stream not in STREAMS:
        raise ValueError(f"unknown stream {stream!r}; add it to STREAMS")
    entropy = int.from_bytes(_sha256(suite_seed, case_id, stream), "big")
    return np.random.default_rng(np.random.SeedSequence(entropy))


def opaque_case_id(suite_seed: str, case_id: str) -> str:
    """Agent-facing case ID (plan D1). Depends on the secret seed, so the mapping to the
    human ID (and hence the tier) cannot be computed from public information."""
    return "c-" + _sha256(suite_seed, "opaque", case_id).hex()[:10]
