"""Text, JSON and CSV output."""

from __future__ import annotations

import csv
import io
import json
from collections import Counter

from .analyze import ClauseResult
from .complaints import Complaint
from .trends import Alert, TrendRow


def overview(results: list[ClauseResult]) -> list[dict]:
    by_aspect: dict[str, Counter] = {}
    for r in results:
        by_aspect.setdefault(r.aspect, Counter())[r.label] += 1
    rows = []
    for aspect, c in by_aspect.items():
        n = sum(c.values())
        rows.append({"aspect": aspect, "mentions": n, "positive": c["positive"],
                     "negative": c["negative"], "neutral": c["neutral"],
                     "net": round((c["positive"] - c["negative"]) / n, 3)})
    return sorted(rows, key=lambda r: (r["net"], -r["mentions"]))


def trend_csv(rows: list[TrendRow]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["week", "product", "aspect", "mentions", "positive", "negative", "neutral",
                "net", "neg_share"])
    for t in rows:
        w.writerow([t.week.isoformat(), t.product, t.aspect, t.mentions, t.positive,
                    t.negative, t.neutral, t.net, t.neg_share])
    return buf.getvalue()


def to_text(n_reviews: int, results: list[ClauseResult], found: list[Alert],
            complaints: dict[str, list[Complaint]], model_note: str) -> str:
    lines = [f"reviewpulse: {n_reviews} reviews, {len(results)} aspect mentions ({model_note})", ""]
    lines.append(f"{'aspect':<10} {'mentions':>8} {'pos':>5} {'neg':>5} {'net':>6}")
    for row in overview(results):
        lines.append(f"{row['aspect']:<10} {row['mentions']:>8} {row['positive']:>5} "
                     f"{row['negative']:>5} {row['net']:>+6.2f}")
    lines.append("")
    lines.append(f"Alerts ({len(found)}):" if found else "Alerts: none")
    lines += [f"  - {a.describe()}" for a in found]
    if complaints:
        lines.append("")
        lines.append("Top complaints:")
        for aspect, items in complaints.items():
            joined = "; ".join(f'"{c.phrase}" ({c.reviews} reviews, e.g. {", ".join(c.examples)})'
                               for c in items)
            lines.append(f"  {aspect}: {joined}")
    return "\n".join(lines) + "\n"


def to_json(n_reviews: int, results: list[ClauseResult], rows: list[TrendRow],
            found: list[Alert], complaints: dict[str, list[Complaint]], model_note: str) -> str:
    data = {
        "reviews": n_reviews,
        "mentions": len(results),
        "model": model_note,
        "overview": overview(results),
        "sources": dict(Counter(r.source for r in results)),
        "alerts": [{"week": a.week.isoformat(), "product": a.product, "aspect": a.aspect,
                    "neg_share": a.neg_share, "baseline": a.baseline,
                    "negative": a.negative, "mentions": a.mentions} for a in found],
        "complaints": {k: [{"phrase": c.phrase, "reviews": c.reviews,
                            "examples": list(c.examples), "sample": c.sample} for c in v]
                       for k, v in complaints.items()},
        "weekly": [{"week": t.week.isoformat(), "product": t.product, "aspect": t.aspect,
                    "mentions": t.mentions, "negative": t.negative, "net": t.net,
                    "neg_share": t.neg_share} for t in rows],
    }
    return json.dumps(data, indent=2) + "\n"
