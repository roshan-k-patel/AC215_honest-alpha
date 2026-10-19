import pytest
import yaml
from pydantic import ValidationError

from generator.config import SuiteSpec, load_spec


def _raw(spec_path):
    return yaml.safe_load(spec_path.read_text())


def test_suite_v1_parses(spec_path):
    spec = load_spec(spec_path)
    assert [t.id for t in spec.tiers] == [0, 1]
    assert spec.tiers[1].planted[0].sign == "published"
    assert spec.split.holdout_frac == 0.30 and spec.split.holdout_one_sided


def test_spec_hash_ignores_comments_and_key_order(spec_path, tmp_path):
    raw = _raw(spec_path)
    reordered = dict(reversed(list(raw.items())))
    p = tmp_path / "spec.yaml"
    p.write_text(yaml.safe_dump(reordered, sort_keys=False))  # no comments
    assert load_spec(p).spec_hash() == load_spec(spec_path).spec_hash()


def test_spec_hash_changes_with_values(spec_path):
    raw = _raw(spec_path)
    raw["tiers"][1]["planted"][0]["tau_holdout"] = 3.0
    assert SuiteSpec.model_validate(raw).spec_hash() != load_spec(spec_path).spec_hash()


def test_typo_key_rejected(spec_path):
    raw = _raw(spec_path)
    raw["split"]["holdout_fraction"] = 0.2
    with pytest.raises(ValidationError):
        SuiteSpec.model_validate(raw)


def test_controls_must_be_excluded_from_pool(spec_path):
    raw = _raw(spec_path)
    raw["pool"]["exclude"] = ["Price"]
    with pytest.raises(ValidationError, match="controls must be excluded"):
        SuiteSpec.model_validate(raw)


def test_no_seed_in_public_spec(spec_path):
    # The suite seed is secret (plan D2); no key anywhere in the public YAML may carry it.
    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from keys(v)

    assert not [k for k in keys(_raw(spec_path)) if "seed" in str(k).lower()]
