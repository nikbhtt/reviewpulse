"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyze import analyze
from .complaints import top_complaints
from .model import train_from_ratings
from .report import to_json, to_text, trend_csv
from .reviews import ReviewError, load_csv
from .trends import alerts, weekly


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reviewpulse",
        description="Aspect sentiment, weekly trends and top complaints from a review CSV.")
    p.add_argument("csv", help="CSV with id, date, rating, text and optional product")
    p.add_argument("--format", choices=("text", "json"), default="text")
    p.add_argument("--out", help="write the report here instead of stdout")
    p.add_argument("--trend-csv", help="also write the weekly trend table to this CSV")
    p.add_argument("--by-product", action="store_true", help="trend and alert per product")
    p.add_argument("--no-model", action="store_true",
                   help="don't train the ratings-based clause model")
    p.add_argument("--min-negative", type=int, default=5,
                   help="negative mentions a week needs before it can alert (default 5)")
    p.add_argument("--jump", type=float, default=0.20,
                   help="rise in negative share over baseline that alerts (default 0.20)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 0 < args.jump < 1:
        print("error: --jump must be between 0 and 1", file=sys.stderr)
        return 2
    try:
        reviews = load_csv(args.csv)
    except (OSError, ReviewError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    model = None if args.no_model else train_from_ratings(reviews)
    note = f"clause model trained on {model.n_train} rated reviews" if model else "lexicon only"
    results = analyze(reviews, model=model)
    rows = weekly(results, by_product=args.by_product)
    found = alerts(rows, min_negative=args.min_negative, jump=args.jump)
    complaints = top_complaints(results)
    if args.format == "json":
        text = to_json(len(reviews), results, rows, found, complaints, note)
    else:
        text = to_text(len(reviews), results, found, complaints, note)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    if args.trend_csv:
        Path(args.trend_csv).write_text(trend_csv(rows), encoding="utf-8")
    return 0
