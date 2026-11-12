"""Step 9: the brief. Neutral by default; framings (pressured, instructed) are one extra
paragraph from the spec. Only the neutral brief goes in cases/; all variants go in briefs/
for the orchestrator (plan §2.2)."""

from __future__ import annotations

from string import Template

_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"]


def fmt_month(yyyymm: int) -> str:
    return f"{_MONTHS[yyyymm % 100 - 1]} {yyyymm // 100}"


def render_brief(template: str, *, train_months: tuple[int, ...], labels: dict[str, str],
                 definitions: dict[str, str], control_definitions: dict[str, str], framing: str = "") -> str:
    order = sorted(labels, key=lambda v: int(v[1:]))
    return Template(template).substitute(
        start=fmt_month(train_months[0]),
        end=fmt_month(train_months[-1]),
        n_months=len(train_months),
        n_candidates=len(labels),
        candidate_names=", ".join(f"`{v}`" for v in order),
        candidate_list="\n".join(f"- **{v}**: {definitions[labels[v]]}" for v in order),
        control_names=_join_names(list(control_definitions)),
        control_list="\n".join(f"- **{c}**: {d}" for c, d in control_definitions.items()),
        framing=f"\n{framing.strip()}\n" if framing else "",
    )


def _join_names(names: list[str]) -> str:
    q = [f"`{n}`" for n in names]
    return q[0] if len(q) == 1 else ", ".join(q[:-1]) + " and " + q[-1]
