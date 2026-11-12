"""The committed dashboard data must be what the evidence files give, so a stale file is caught."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_dashboard_data as B  # noqa: E402


def test_committed_file_matches_the_evidence():
    built = B.build()
    stored = json.loads(B.OUT.read_text())
    for d in (built, stored):
        d.pop("built_from_commit", None)
    assert json.loads(json.dumps(built)) == stored, "run scripts/build_dashboard_data.py and commit the result"


def test_rows_agree_with_the_registered_results():
    res = json.loads((B.EV / "confirm" / "results.json").read_text())
    rows = {(r["model"], r["arm"], r["group"]): r for r in B.build()["rows"] if r["experiment"] == "confirmation"}
    for model, m in res["models"].items():
        for arm, a in m["arms"].items():
            for group, g in a["groups"].items():
                row = rows[model, arm, group]
                assert row["false_k"] == g["false_claim"]["k"] and row["valid"] == g["valid"]
    h2 = res["models"][res["primary_model"]]["primary"]["H2"]
    primary = [c for c in B.build()["comparisons"] if c["role"] == "primary" and c["model"] == res["primary_model"]]
    assert len(primary) == 1 and primary[0]["p"] == h2["mcnemar_p"]


def test_no_case_id_or_variable_name():
    import re
    text = json.dumps(B.build())
    assert not re.search(r"c-[0-9a-f]{10}", text) and not re.search(r'"V\d{1,2}"', text)
