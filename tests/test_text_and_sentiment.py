from reviewpulse.sentiment import score_clause
from reviewpulse.text import aspects_in, clauses, tokens


def test_contrast_words_split_but_lists_without_aspects_do_not():
    assert clauses("Delivery was fast but the box was crushed.") == [
        "Delivery was fast", "the box was crushed"]
    # "fast and polite" has one aspect, so it stays one clause.
    assert clauses("Delivery was fast and polite") == ["Delivery was fast and polite"]
    # Both sides of the comma name an aspect, so they split.
    assert clauses("Delivery was fast, and the price was fair") == [
        "Delivery was fast", "the price was fair"]


def test_aspect_prefixes_and_contractions():
    assert aspects_in(tokens("It was delivered with a broken zipper")) == ["delivery", "quality"]
    assert "wasnt" in tokens("It wasn't great")


def test_negation_flips_and_softens():
    assert score_clause("Delivery was fast", "delivery").score == 1.0
    assert score_clause("Delivery wasn't fast at all", "delivery").score == -0.75
    assert score_clause("The quality is not bad", "quality").score > 0


def test_intensifier_and_phrases():
    assert score_clause("Shipping was very slow", "delivery").score == -1.5
    lex = score_clause("Tracking says delivered but it never arrived", "delivery")
    assert lex.score < 0 and "never arrived" in lex.cues


def test_same_word_means_different_things_per_aspect():
    assert score_clause("The price is cheap", "price").score > 0
    assert score_clause("The material feels cheap", "quality").score < 0
