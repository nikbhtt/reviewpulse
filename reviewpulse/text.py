"""Tokenising reviews and splitting them into clauses that talk about one thing."""

from __future__ import annotations

import re

from .lexicon import ASPECTS

_SENT_SPLIT = re.compile(r"[.!?;\n]+|\s+-\s+")
_CONTRAST = re.compile(r"\b(?:but|however|though|although|whereas|except that|yet)\b", re.I)
_SOFT_SPLIT = re.compile(r"(,|\band\b)", re.I)
_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)?")


def normalise(text: str) -> str:
    """Lowercase and fold contractions so negation is one token: "wasn't" -> "wasnt"."""
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"(\w)n't\b", r"\1nt", text)
    text = text.replace("can't", "cant").replace("won't", "wont")
    return text


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(normalise(text))


def _match(token: str, pattern: str) -> bool:
    if pattern.endswith("*"):
        return token.startswith(pattern[:-1])
    return token == pattern


def aspects_in(toks: list[str]) -> list[str]:
    """Aspects mentioned in a token list, in catalogue order."""
    found = []
    for aspect, patterns in ASPECTS.items():
        if any(_match(t, p) for t in toks for p in patterns):
            found.append(aspect)
    return found


def aspect_positions(toks: list[str], aspect: str) -> list[int]:
    return [i for i, t in enumerate(toks) if any(_match(t, p) for p in ASPECTS[aspect])]


def clauses(text: str) -> list[str]:
    """Split a review into clauses.

    Sentences and contrast words ("but", "however") always split. A comma or "and" only
    splits when both sides mention an aspect, so "fast and well packed" stays whole while
    "delivery was fast, and the price was fair" becomes two clauses.
    """
    out: list[str] = []
    for sentence in _SENT_SPLIT.split(text):
        for part in _CONTRAST.split(sentence):
            part = part.strip(" ,")
            if not part:
                continue
            bits = _SOFT_SPLIT.split(part)  # text, sep, text, sep, ...
            if len(bits) == 1:
                out.append(part)
                continue
            # Re-join a piece onto the previous one (with its original separator) unless
            # both sides name an aspect.
            merged: list[str] = [bits[0]]
            for sep, piece in zip(bits[1::2], bits[2::2]):
                if aspects_in(tokens(piece)) and aspects_in(tokens(merged[-1])):
                    merged.append(piece)
                else:
                    merged[-1] = merged[-1] + sep + piece
            merged = [m.strip(" ,") for m in merged if m.strip(" ,")]
            out.extend(merged)
    return out
