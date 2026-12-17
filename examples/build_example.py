"""Write a synthetic review export with a known story, plus the ground truth labels.

Six weeks of reviews for three products. Two problems start part-way through:
- from week 4 the shop switches courier and delivery complaints jump;
- from week 5 the steel bottle's price goes up, so its reviews mention price more often and
  mostly negatively.
Every clause comes from a template with a known aspect and sentiment, so the analysis can be
scored against truth.csv. Some templates carry no sentiment words at all ("the parcel took
nine days to show up"), which only the ratings-trained model or the star rating can label.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
START = date(2026, 10, 26)  # a Monday
PRODUCTS = ["Trail Backpack", "Steel Bottle", "Desk Lamp"]

T = {
    ("delivery", "positive"): ["Delivery was fast", "Arrived two days early", "Shipping was quick",
                               "The courier was polite", "Delivered on time as promised"],
    ("delivery", "negative"): ["Delivery was late by a week", "Shipping was very slow",
                               "Delivery delayed twice", "The courier left it at the wrong gate",
                               "The parcel took nine days to show up",
                               "Tracking said delivered but the parcel never arrived"],
    ("price", "positive"): ["Price is fair for what you get", "Good value for money",
                            "Worth every rupee", "Price is low compared to other shops"],
    ("price", "negative"): ["Too expensive for what it is", "Overpriced after the latest price hike",
                            "The price went up so it is not worth it now",
                            "Costly compared to last month"],
    ("quality", "positive"): ["Build quality is excellent", "The stitching is solid",
                              "The material feels premium", "Quality is great"],
    ("quality", "negative"): ["The fabric ripped after a week", "Feels cheap, the material is thin",
                              "The handle broke on day two", "Quality is poor"],
    ("packaging", "positive"): ["Packaging was neat", "The box was intact"],
    ("packaging", "negative"): ["The box was crushed", "Packaging was torn"],
    ("service", "positive"): ["Support resolved my issue quickly", "Customer service was helpful",
                              "Got a replacement within two days"],
    ("service", "negative"): ["Support was rude", "Still waiting for a refund",
                              "No reply from support after three emails"],
    ("size", "positive"): ["Fits perfectly", "True to size"],
    ("size", "negative"): ["The size runs small", "Too tight around the shoulders"],
}
ASPECT_WEIGHTS = {"delivery": 4, "price": 3, "quality": 4, "packaging": 1, "service": 1, "size": 1}


def neg_rate(aspect: str, week: int, product: str) -> float:
    if aspect == "delivery" and week >= 3:
        return 0.65
    if aspect == "price" and product == "Steel Bottle" and week >= 4:
        return 0.75
    return 0.15


def build(seed: int = 7, per_week: int = 45) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    aspects = list(ASPECT_WEIGHTS)
    weights = [ASPECT_WEIGHTS[a] for a in aspects]
    reviews, truth = [], []
    n = 0
    for week in range(6):
        for _ in range(per_week):
            n += 1
            rid = f"R{n:04d}"
            product = rng.choice(PRODUCTS)
            if product != "Trail Backpack":
                pool = [a for a in aspects if a != "size"]
                pw = [ASPECT_WEIGHTS[a] for a in pool]
            else:
                pool, pw = aspects, weights
            k = 1 if rng.random() < 0.6 else 2
            picked: list[str] = []
            if product == "Steel Bottle" and week >= 4 and rng.random() < 0.6:
                picked.append("price")  # after a price rise people talk about price
            while len(picked) < k:
                a = rng.choices(pool, pw)[0]
                if a not in picked:
                    picked.append(a)
            parts = []
            for a in picked:
                label = "negative" if rng.random() < neg_rate(a, week, product) else "positive"
                parts.append((a, label, rng.choice(T[(a, label)])))
                truth.append({"review_id": rid, "aspect": a, "label": label})
            labels = {p[1] for p in parts}
            if labels == {"positive"}:
                rating = rng.choice([4, 5, 5])
            elif labels == {"negative"}:
                rating = rng.choice([1, 1, 2])
            else:
                rating = 3
            if len(parts) == 1:
                text = parts[0][2] + "."
            else:
                joiner = " but " if parts[0][1] != parts[1][1] else ". "
                second = parts[1][2]
                second = second[0].lower() + second[1:] if joiner == " but " else second
                text = parts[0][2] + joiner + second + "."
            day = START + timedelta(days=7 * week + rng.randrange(7))
            reviews.append({"id": rid, "date": day.isoformat(), "product": product,
                            "rating": rating, "text": text})
    return reviews, truth


def write(out_dir: Path = HERE) -> tuple[Path, Path]:
    reviews, truth = build()
    rp, tp = out_dir / "reviews.csv", out_dir / "truth.csv"
    with open(rp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "date", "product", "rating", "text"])
        w.writeheader()
        w.writerows(reviews)
    with open(tp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["review_id", "aspect", "label"])
        w.writeheader()
        w.writerows(truth)
    return rp, tp


if __name__ == "__main__":
    rp, tp = write()
    print(f"wrote {rp} and {tp}")
