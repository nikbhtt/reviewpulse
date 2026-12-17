"""Score reviewpulse against the synthetic ground truth from build_example.py."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reviewpulse.analyze import analyze  # noqa: E402
from reviewpulse.model import train_from_ratings  # noqa: E402
from reviewpulse.reviews import load_csv  # noqa: E402


def evaluate(reviews_csv: Path, truth_csv: Path, use_model: bool = True) -> dict:
    reviews = load_csv(reviews_csv)
    model = train_from_ratings(reviews) if use_model else None
    results = analyze(reviews, model=model)
    predicted: dict[tuple[str, str], str] = {}
    for r in results:  # a review-aspect takes its first non-neutral clause
        key = (r.review_id, r.aspect)
        if predicted.get(key, "neutral") == "neutral":
            predicted[key] = r.label
    with open(truth_csv, newline="", encoding="utf-8") as fh:
        truth = {(row["review_id"], row["aspect"]): row["label"] for row in csv.DictReader(fh)}
    found = [k for k in truth if k in predicted]
    correct = sum(1 for k in found if predicted[k] == truth[k])
    return {
        "truth_mentions": len(truth),
        "aspect_recall": round(len(found) / len(truth), 3),
        "aspect_precision": round(len(found) / len(predicted), 3),
        "label_accuracy": round(correct / len(found), 3),
        "neutral": sum(1 for k in found if predicted[k] == "neutral"),
    }


if __name__ == "__main__":
    here = Path(__file__).parent
    for flag in (False, True):
        print("model" if flag else "lexicon only", evaluate(here / "reviews.csv", here / "truth.csv", flag))
