"""A small clause classifier trained on the shop's own star ratings (weak supervision).

Reviews that are a single clause and rated 1-2 or 4-5 become training examples. The model
is only consulted when the lexicon finds no sentiment words, so it fills gaps such as
"the parcel took nine days" without overriding explicit wording.
"""

from __future__ import annotations

from dataclasses import dataclass

from .reviews import Review
from .text import aspects_in, clauses, tokens

MIN_PER_CLASS = 15


@dataclass
class ClauseModel:
    pipeline: object
    n_train: int

    def predict(self, texts: list[str]) -> list[tuple[str, float]]:
        if not texts:
            return []
        probs = self.pipeline.predict_proba(texts)
        classes = list(self.pipeline.classes_)
        out = []
        for row in probs:
            best = max(range(len(classes)), key=lambda k: row[k])
            out.append((classes[best], float(row[best])))
        return out


def training_examples(reviews: list[Review]) -> tuple[list[str], list[str]]:
    texts, labels = [], []
    for r in reviews:
        if r.rating is None or r.rating == 3:
            continue
        parts = [c for c in clauses(r.text) if aspects_in(tokens(c))]
        if len(parts) != 1:
            continue
        texts.append(parts[0])
        labels.append("negative" if r.rating <= 2 else "positive")
    return texts, labels


def train_from_ratings(reviews: list[Review]) -> ClauseModel | None:
    """Train TF-IDF + logistic regression, or return None if there isn't enough signal."""
    texts, labels = training_examples(reviews)
    if min(labels.count("negative"), labels.count("positive")) < MIN_PER_CLASS:
        return None
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
    except ImportError:  # scikit-learn is optional
        return None
    pipe = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=1000, class_weight="balanced"),
    )
    pipe.fit(texts, labels)
    return ClauseModel(pipe, len(texts))
