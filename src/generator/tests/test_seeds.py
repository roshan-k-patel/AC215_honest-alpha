import os
import subprocess
import sys

import numpy as np
import pytest

from generator import seeds
from conftest import TEST_SEED


def test_seed_validation():
    assert seeds.validate_suite_seed("  " + TEST_SEED.upper() + "\n") == TEST_SEED
    for bad in ["1234", "z" * 32, TEST_SEED[:-1]]:
        with pytest.raises(ValueError):
            seeds.validate_suite_seed(bad)


def test_load_seed_env_takes_precedence_over_file(tmp_path):
    f = tmp_path / "seed"
    f.write_text("f" * 32 + "\n")
    assert seeds.load_suite_seed({seeds.SEED_FILE_ENV: str(f)}) == "f" * 32
    assert seeds.load_suite_seed({seeds.SEED_ENV: TEST_SEED, seeds.SEED_FILE_ENV: str(f)}) == TEST_SEED
    with pytest.raises(FileNotFoundError):
        seeds.load_suite_seed({seeds.SEED_FILE_ENV: str(tmp_path / "missing")})


def test_namespaced_seed():
    assert seeds.namespaced_seed(TEST_SEED, None) == TEST_SEED  # v1: the team seed itself
    v2 = seeds.namespaced_seed(TEST_SEED, "v2")
    assert seeds.validate_suite_seed(v2) == v2 and v2 != TEST_SEED
    assert v2 != seeds.namespaced_seed(TEST_SEED, "v3")
    # the point: the same case ID gets unrelated draws in different suite versions
    assert seeds.case_seed(v2, "1-01") != seeds.case_seed(TEST_SEED, "1-01")
    assert seeds.opaque_case_id(v2, "1-01") != seeds.opaque_case_id(TEST_SEED, "1-01")


def test_case_seed_golden_value():
    # Pinned: if this changes, every released suite would rebuild differently.
    assert seeds.case_seed(TEST_SEED, "0-01") == GOLDEN_CASE_SEED
    assert seeds.opaque_case_id(TEST_SEED, "0-01") == GOLDEN_OPAQUE_ID


def test_case_seed_independent_of_python_hash_salt():
    code = f"from generator.seeds import case_seed; print(case_seed({TEST_SEED!r}, '1-03'))"
    outs = {
        subprocess.run([sys.executable, "-c", code], env={**os.environ, "PYTHONHASHSEED": salt},
                       capture_output=True, text=True, check=True).stdout
        for salt in ("1", "2")
    }
    assert len(outs) == 1


def test_streams_reproducible_and_independent():
    a1 = seeds.rng(TEST_SEED, "1-01", "shuffle").random(5)
    a2 = seeds.rng(TEST_SEED, "1-01", "shuffle").random(5)
    b = seeds.rng(TEST_SEED, "1-01", "draw").random(5)
    c = seeds.rng(TEST_SEED, "1-02", "shuffle").random(5)
    np.testing.assert_array_equal(a1, a2)
    assert not np.allclose(a1, b) and not np.allclose(a1, c)
    with pytest.raises(ValueError):
        seeds.rng(TEST_SEED, "1-01", "shufle")


def test_opaque_ids_depend_on_secret_seed():
    oid = seeds.opaque_case_id(TEST_SEED, "0-01")
    assert oid.startswith("c-") and len(oid) == 12
    assert "0-01" not in oid
    assert oid != seeds.opaque_case_id(TEST_SEED, "0-02")
    assert oid != seeds.opaque_case_id("f" * 32, "0-01")


# sha256("0123456789abcdef0123456789abcdef:0-01") as a big-endian integer, and the opaque ID.
GOLDEN_CASE_SEED = 1122668095091092565925718495765365189876590908685572939593440088068981327307
GOLDEN_OPAQUE_ID = "c-54b36506e2"
