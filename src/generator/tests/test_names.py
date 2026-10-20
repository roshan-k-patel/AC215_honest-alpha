from generator.names import is_plain_word, scrub_definition

SHORT = {"PriceDelaySlope": "Price delay coeff", "Mom6m": "Momentum (6 month)",
         "Mom6mJunk": "Junk stock momentum", "Cash": "Cash to assets", "hire": "Employment growth"}


def test_plain_words():
    assert is_plain_word("Cash") and is_plain_word("hire")
    assert not is_plain_word("BetaFP") and not is_plain_word("Mom6m") and not is_plain_word("BM")


def test_scrub_self_and_others():
    text = "Define PriceDelaySlope as x. Uses Mom6m and Mom6mJunk; Cash is cash. Replace hire with 0."
    out = scrub_definition(text, "PriceDelaySlope", SHORT)
    assert out == ('Define this variable as x. Uses "Momentum (6 month)" and "Junk stock momentum"; '
                   "Cash is cash. Replace hire with 0.")


def test_scrub_leaves_latex_and_substrings():
    assert scrub_definition("$Mom6m_t$ and Mom6ms", "X", SHORT) == "$Mom6m_t$ and Mom6ms"
