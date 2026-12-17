"""Turn reviews into one labelled row per (clause, aspect)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .model import ClauseModel
from .reviews import Review
from .sentiment import score_clause
from .text import aspects_in, clauses, tokens

LEXICON_MIN = 0.5
MODEL_MIN = 0.7


@dataclass(frozen=True)
class ClauseResult:
    review_id: str
    date: date
    product: str
    aspect: str
    clause: str
    label: str  # positive | negative | neutral
    score: float
    source: str  # lexicon | model | rating | none
    cues: tuple[str, ...]


def _from_rating(rating: int | None) -> str | None:
    if rating is None or rating == 3:
        return None
    return "negative" if rating <= 2 else "positive"


def analyze(reviews: list[Review], model: ClauseModel | None = None,
            use_ratings: bool = True) -> list[ClauseResult]:
    """Label every aspect mention.

    Order of evidence: explicit wording (lexicon), then the ratings-trained model, then the
    star rating itself when the review talks about only one aspect. Anything else is neutral,
    and every row records which source decided it.
    """
    pending: list[tuple[Review, str, str, float, tuple[str, ...], int]] = []
    for r in reviews:
        parts = [(c, aspects_in(tokens(c))) for c in clauses(r.text)]
        parts = [(c, a) for c, a in parts if a]
        n_mentions = sum(len(a) for _, a in parts)
        for clause, aspects in parts:
            for aspect in aspects:
                lex = score_clause(clause, aspect)
                pending.append((r, clause, aspect, lex.score, lex.cues, n_mentions))

    undecided = [p[1] for p in pending if abs(p[3]) < LEXICON_MIN]
    predictions = dict(zip(undecided, model.predict(undecided))) if model else {}

    results: list[ClauseResult] = []
    for r, clause, aspect, score, cues, n_mentions in pending:
        label, source = "neutral", "none"
        if score >= LEXICON_MIN:
            label, source = "positive", "lexicon"
        elif score <= -LEXICON_MIN:
            label, source = "negative", "lexicon"
        elif clause in predictions and predictions[clause][1] >= MODEL_MIN:
            label, source = predictions[clause][0], "model"
        elif use_ratings and n_mentions == 1 and _from_rating(r.rating):
            label, source = _from_rating(r.rating), "rating"
        results.append(ClauseResult(r.id, r.date, r.product, aspect, clause, label, score,
                                    source, cues))
    return results
