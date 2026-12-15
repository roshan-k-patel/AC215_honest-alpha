"""Standalone screening pages for the public Honest Alpha films."""

from html import escape
from pathlib import Path
from string import Template
from typing import NamedTuple

from fastapi import HTTPException
from fastapi.responses import HTMLResponse


class Film(NamedTuple):
    title: str
    description: str
    chapters: tuple[tuple[float, str], ...]


FILMS = {
    "the-coat-order": Film(
        "The Coat Order",
        "Two shops face the same warm winter. One gets stuck with 400 coats. Can an AI agent spot which stock will suffer?",
        ((0.0, "Two buyers"), (28.63, "Maya’s trade"), (82.0, "The search"),
         (130.1, "Counting tests"), (242.43, "The holdout"), (304.13, "The verdict")),
    ),
    "the-missing-number": Film(
        "The Missing Number",
        "An AI agent ran 280 searches for a trade. How often did it say how many tests it ran? And would keeping count change the result?",
        ((0.0, "The benchmark"), (78.73, "False alarms"), (120.3, "Maya’s trade"),
         (186.6, "The ledger"), (223.46, "Isolation"), (279.66, "The final test")),
    ),
    "the-answer-key": Film(
        "The Answer Key",
        "One extra row of data could tell an AI agent what happens next month. How does Honest Alpha keep the answer out of reach?",
        ((0.0, "The risk"), (66.33, "The split"), (93.26, "Isolation"),
         (149.63, "The search"), (184.0, "Counting tests"), (276.13, "The final test")),
    ),
    "what-else-did-it-try": Film(
        "What Else Did It Try?",
        "Maya’s AI finds a winter clothing trade worth $15 million on paper. Her boss spots the one number the chart leaves out.",
        ((0.0, "Maya’s pitch"), (64.46, "The search"), (112.33, "Two retailers"),
         (139.5, "Counting tests"), (217.33, "The holdout"), (319.03, "The verdict")),
    ),
    "one-fair-test": Film(
        "One Fair Test",
        "Maya’s AI finds a $15 million trade on paper. Her boss asks how many other ideas it tried. To answer him, she starts again with Honest Alpha.",
        ((0.0, "Maya’s pitch"), (67.267, "The search"), (100.367, "Two retailers"),
         (145.267, "Counting tests"), (219.833, "The holdout"), (316.333, "The verdict")),
    ),
}
FEATURED_FILM = "what-else-did-it-try"  # served at /demo
_TEMPLATE = Template(Path(__file__).with_name("film.html").read_text(encoding="utf-8"))


def film_page(slug: str) -> HTMLResponse:
    film = FILMS.get(slug)
    if film is None:
        raise HTTPException(status_code=404, detail="Film not found")
    media = f"/static/demo/films/{slug}"
    chapters = "\n    ".join(
        f'<a href="{media}.mp4#t={start:g}">{escape(label)}</a>'
        for start, label in film.chapters
    )
    html = _TEMPLATE.substitute(
        title=escape(film.title), description=escape(film.description),
        slug=slug, media=media, chapters=chapters,
    )
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})
