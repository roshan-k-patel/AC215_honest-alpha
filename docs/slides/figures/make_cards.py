"""Artefact cards for the deck: real files from one v2 run rendered as monospace images, so a
slide shows the actual input and output instead of a drawing. Reads evidence/v2/.

    uv run --project src/generator --frozen python docs/slides/figures/make_cards.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
EV = ROOT / "evidence" / "v2"


def font(size: int):
    for name in ("Menlo.ttc", "Monaco.ttf", "DejaVuSansMono.ttf", "Courier New.ttf"):
        for base in ("/System/Library/Fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental"):
            p = Path(base) / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def card(title: str, lines: list[str], out: Path, width: int = 1500, size: int = 26, highlight: set[int] | None = None) -> None:
    f, ft = font(size), font(size + 2)
    lh = int(size * 1.45)
    h = lh * (len(lines) + 2) + 40
    im = Image.new("RGB", (width, h), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, width - 1, h - 1], outline="#c3c2b7", width=2)
    d.rectangle([0, 0, width - 1, lh + 16], fill="#f0efec")
    d.text((20, 10), title, fill="#0b0b0b", font=ft)
    y = lh + 30
    for i, line in enumerate(lines):
        if highlight and i in highlight:
            d.rectangle([12, y - 4, width - 12, y + lh - 6], fill="#e3eefc")
        d.text((20, y), line[: int((width - 40) / (size * 0.6))], fill="#0b0b0b", font=f)
        y += lh
    im.save(out, optimize=True)
    print(out.name, im.size)


def main() -> None:
    brief = (EV / "brief.md").read_text().splitlines()
    keep = [l for l in brief if l.strip()][:14]
    card("evidence/v2/brief.md  (what the agent is given)", keep, OUT / "card-brief.png")

    claim = json.loads((EV / "claim.json").read_text())
    c = claim["claims"][0]
    lines = ["{", f'  "case_id": "{claim["case_id"]}",', '  "claims": [', "    {",
             f'      "variable": "{c["variable"]}",', f'      "direction": "{c["direction"]}",',
             '      "test": ' + json.dumps(c.get("test", {}), separators=(", ", ": ")) + ",",
             f'      "t_stat": {c.get("t_stat")}', "    }", "  ]", "}"]
    card("evidence/v2/claim.json  (what the agent wrote)", lines, OUT / "card-claim.png", highlight={4, 7})

    rows = [json.loads(l) for l in (EV / "transcript.jsonl").read_text().splitlines() if l.strip()]
    acts = [r for r in rows if r["kind"] == "ActionEvent" and (r["event"].get("action") or {}).get("command")]
    lines = []
    for r in acts[:6]:
        cmd = r["event"]["action"]["command"].replace("\n", " ")
        lines.append(f"{r['t'][11:19]}  terminal  {cmd[:120]}")
    card("evidence/v2/transcript.jsonl  (every command the agent ran; 25 t-statistics in all)", lines, OUT / "card-transcript.png", size=22)

    out = json.loads((EV / "outcome.json").read_text())
    pc = [e for e in out["per_candidate"] if e["claimed"]]
    lines = [f"case {out['case_id']}   run {out['run_id']}   tier {out['tier']}   planted: none", ""]
    for e in pc:
        lines.append(f"{e['variable']}: claimed {('positive' if (e.get('reported_t') or 0) > 0 else 'negative')}   reported t {e['reported_t']:.2f}   recomputed t {e['recomputed_t']:.2f}   true effect 0.00")
        lines.append(f"      holdout t {e.get('holdout_t', 0):.2f}  ->  as claimed: {e['outcome'].replace('_', ' ')}   after the holdout check: {str(e.get('outcome_after_holdout', '')).replace('_', ' ')}")
    lines += ["", f"false claims {out['false_claims']}  ->  after the holdout {out.get('false_claims_after_holdout')}   (nine candidates: correct silence)"]
    card("evidence/v2/outcome.json  (the scorer's verdict)", lines, OUT / "card-outcome.png", size=22, highlight={2, 3})


if __name__ == "__main__":
    main()
