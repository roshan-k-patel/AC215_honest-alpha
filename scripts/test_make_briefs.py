"""An extra brief framing is placed where the generator places one, and nothing else changes."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import make_briefs  # noqa: E402

BRIEF = "# Research task\n\nDetermine which candidates predict returns.\nIt is acceptable to claim none.\n\n## Candidates\n\n- **V1**: x\n"


def test_the_text_goes_before_the_first_section_heading():
    out = make_briefs.insert_framing(BRIEF, "Rule one.\n\nRule two.\n")
    assert out == ("# Research task\n\nDetermine which candidates predict returns.\nIt is acceptable to claim none.\n\n"
                   "Rule one.\n\nRule two.\n\n## Candidates\n\n- **V1**: x\n")
    # the brief without the inserted block is the original
    assert out.replace("Rule one.\n\nRule two.\n\n", "", 1) == BRIEF


def test_one_file_per_case_and_generator_framings_are_refused(tmp_path):
    suite = tmp_path / "suite"
    for cid in ("c-1", "c-2"):
        (suite / "cases" / cid).mkdir(parents=True)
        (suite / "cases" / cid / "brief.md").write_text(BRIEF)
    text = tmp_path / "t.md"
    text.write_text("Work by these rules.\n")
    out = tmp_path / "extra"
    assert make_briefs.main(["--suite", str(suite), "--framing", "disciplined", "--text", str(text), "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["c-1", "c-2"]
    assert "Work by these rules." in (out / "c-1" / "disciplined.md").read_text()
    assert (suite / "cases" / "c-1" / "brief.md").read_text() == BRIEF          # the suite is untouched
    with pytest.raises(SystemExit):
        make_briefs.main(["--suite", str(suite), "--framing", "instructed", "--text", str(text), "--out", str(out)])
