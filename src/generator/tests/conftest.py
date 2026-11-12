from pathlib import Path

import numpy as np
import pytest

from generator.synthetic import make_synthetic_panel

REPO = Path(__file__).resolve().parents[3]
SPEC_PATH = REPO / "specs" / "suite_v1.yaml"

# Test-only seed (128 bits of hex). Real suites use ../secrets/suite_seed (outside the repo).
TEST_SEED = "0123456789abcdef0123456789abcdef"


@pytest.fixture
def spec_path() -> Path:
    return SPEC_PATH


@pytest.fixture(scope="session")
def panel():
    """Shared read-only synthetic panel (no true effects). Copy before modifying."""
    return make_synthetic_panel(np.random.default_rng(7), n_firms=300, n_months=120)
