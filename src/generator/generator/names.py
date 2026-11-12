"""Keeping Chen–Zimmermann acronyms out of agent-visible text (plan D1).

CZ's "Detailed Definition" often names the variable by its acronym ("Define
PriceDelaySlope as ...") or refers to other signals ("Mom6m"). In the brief:
  - the variable's own acronym      -> "this variable"
  - another signal's acronym        -> that signal's short name, in quotes
Acronyms that are ordinary words ("Cash", "Tax", "hire") are left alone: replacing them
would mangle the prose, and the word itself identifies nothing. The sanity leak check
uses the same rule.
"""

from __future__ import annotations

import re

_PLAIN_WORD = re.compile(r"^[A-Z]?[a-z]+$")


def is_plain_word(name: str) -> bool:
    return bool(_PLAIN_WORD.match(name))


def acronym_pattern(name: str) -> str:
    return rf"(?<![\w$]){re.escape(name)}(?![\w$])"


def scrub_definition(text: str, self_name: str, short_names: dict[str, str]) -> str:
    for name in sorted(short_names, key=len, reverse=True):  # longest first: "Mom6mJunk" before "Mom6m"
        if is_plain_word(name):
            continue
        repl = "this variable" if name == self_name else f'"{short_names[name]}"'
        text = re.sub(acronym_pattern(name), repl, text)
    return text
