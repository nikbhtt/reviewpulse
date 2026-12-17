"""Loading and validating a review export."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

REQUIRED = ("id", "date", "rating", "text")


class ReviewError(ValueError):
    """Raised when the review file can't be used as given."""


@dataclass(frozen=True)
class Review:
    id: str
    date: date
    rating: int | None
    text: str
    product: str = ""


def _parse_date(value: str, row: int) -> date:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ReviewError(f"row {row}: unrecognised date {value!r} (use YYYY-MM-DD)")


def _parse_rating(value: str, row: int) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        rating = int(float(value))
    except ValueError as exc:
        raise ReviewError(f"row {row}: rating {value!r} is not a number") from exc
    if not 1 <= rating <= 5:
        raise ReviewError(f"row {row}: rating {rating} is outside 1-5")
    return rating


def load_csv(path: str | Path) -> list[Review]:
    """Read a CSV with id, date, rating, text and an optional product column."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip().lower() for h in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            raise ReviewError(f"missing column(s): {', '.join(missing)}")
        reviews: list[Review] = []
        seen: set[str] = set()
        for n, raw in enumerate(reader, start=2):
            row = {k.strip().lower(): (v or "") for k, v in raw.items() if k}
            rid = row["id"].strip()
            if not rid:
                raise ReviewError(f"row {n}: empty id")
            if rid in seen:
                raise ReviewError(f"row {n}: duplicate id {rid!r}")
            seen.add(rid)
            text = row["text"].strip()
            if not text:
                continue
            reviews.append(
                Review(
                    id=rid,
                    date=_parse_date(row["date"], n),
                    rating=_parse_rating(row["rating"], n),
                    text=text,
                    product=row.get("product", "").strip(),
                )
            )
    return reviews
