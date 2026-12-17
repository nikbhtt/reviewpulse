"""Top complaint phrases per aspect, counted by distinct reviews."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from .analyze import ClauseResult
from .lexicon import NEGATIVE, NEGATORS, STOPWORDS
from .text import aspects_in, tokens

SAME_COMPLAINT = 0.8  # Jaccard overlap of review ids


@dataclass(frozen=True)
class Complaint:
    aspect: str
    phrase: str
    reviews: int
    examples: tuple[str, ...]
    sample: str


def _phrases(clause: str) -> set[str]:
    # Negators stay inside pairs ("never arrived") but never stand alone.
    words = [t for t in tokens(clause) if t not in STOPWORDS and not t.isdigit()]
    grams = {f"{a} {b}" for a, b in zip(words, words[1:])}
    return grams | {w for w in words if w not in NEGATORS}


def top_complaints(results: list[ClauseResult], top: int = 3, since: date | None = None,
                   min_reviews: int = 2) -> dict[str, list[Complaint]]:
    """For each aspect, the phrases that recur most across negative mentions.

    Two-word phrases come first because they read as a problem ("box crushed"); single
    words are a fallback and never an aspect keyword. A phrase that only repeats words of a
    higher-ranked one is skipped, so the list reads as distinct problems.
    """
    by_aspect: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    samples: dict[tuple[str, str], str] = {}
    for r in results:
        if r.label != "negative" or (since and r.date < since):
            continue
        for phrase in _phrases(r.clause):
            by_aspect[r.aspect][phrase].add(r.review_id)
            samples.setdefault((r.aspect, phrase), r.clause)
    out: dict[str, list[Complaint]] = {}
    for aspect, phrases in by_aspect.items():
        def order(kv):
            # Ties go to phrases that name the problem or the thing: "costly compared"
            # over "compared last", "parcel took" over "days show".
            signal = any(w in NEGATIVE or aspects_in([w]) for w in kv[0].split())
            return (-len(kv[1]), not signal, kv[0])

        bigrams = sorted(((p, i) for p, i in phrases.items() if " " in p), key=order)
        singles = sorted(((p, i) for p, i in phrases.items()
                          if " " not in p and not aspects_in([p])), key=order)
        ranked = bigrams + singles
        chosen: list[Complaint] = []
        chosen_ids: list[set[str]] = []
        used: set[str] = set()
        for phrase, ids in ranked:
            if len(ids) < min_reviews or len(chosen) >= top:
                continue
            words = set(phrase.split())
            if words <= used:
                continue
            # Same reviews, different word pair: it's the same complaint.
            if any(len(ids & prev) / len(ids | prev) >= SAME_COMPLAINT for prev in chosen_ids):
                continue
            chosen.append(Complaint(aspect, phrase, len(ids), tuple(sorted(ids))[:3],
                                    samples[(aspect, phrase)]))
            chosen_ids.append(ids)
            used |= words
        if chosen:
            out[aspect] = chosen
    return dict(sorted(out.items()))
