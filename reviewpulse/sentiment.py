"""Lexicon scoring of one clause for one aspect, with negation and intensifiers."""

from __future__ import annotations

from dataclasses import dataclass

from .lexicon import (ASPECT_POLARITY, INTENSIFIERS, NEGATIVE, NEGATIVE_PHRASES, NEGATORS,
                      POSITIVE, POSITIVE_PHRASES)
from .text import normalise, tokens

NEGATION_WINDOW = 3
NEGATION_FACTOR = -0.75


@dataclass(frozen=True)
class LexScore:
    score: float
    cues: tuple[str, ...]


def word_polarity(word: str, aspect: str) -> int:
    special = ASPECT_POLARITY.get(aspect, {})
    if word in special:
        return special[word]
    if word in POSITIVE:
        return 1
    if word in NEGATIVE:
        return -1
    return 0


def score_clause(clause: str, aspect: str) -> LexScore:
    """Sum word polarities; a negator up to three words before a cue flips and softens it."""
    text = normalise(clause)
    total = 0.0
    cues: list[str] = []
    for phrase, sign in [(p, -1) for p in NEGATIVE_PHRASES] + [(p, 1) for p in POSITIVE_PHRASES]:
        while phrase in text:
            total += sign
            cues.append(phrase)
            text = text.replace(phrase, " ", 1)
    toks = tokens(text)
    for i, tok in enumerate(toks):
        pol = word_polarity(tok, aspect)
        if not pol:
            continue
        weight = float(pol)
        if i and toks[i - 1] in INTENSIFIERS:
            weight *= INTENSIFIERS[toks[i - 1]]
        window = toks[max(0, i - NEGATION_WINDOW):i]
        if any(w in NEGATORS for w in window):
            weight *= NEGATION_FACTOR
            cues.append(f"not {tok}")
        else:
            cues.append(tok)
        total += weight
    return LexScore(round(total, 3), tuple(cues))
