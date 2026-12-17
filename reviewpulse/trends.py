"""Weekly aspect trends and jump alerts."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from .analyze import ClauseResult


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


@dataclass(frozen=True)
class TrendRow:
    week: date
    product: str
    aspect: str
    mentions: int
    positive: int
    negative: int
    neutral: int

    @property
    def net(self) -> float:
        return round((self.positive - self.negative) / self.mentions, 3) if self.mentions else 0.0

    @property
    def neg_share(self) -> float:
        return round(self.negative / self.mentions, 3) if self.mentions else 0.0


@dataclass(frozen=True)
class Alert:
    week: date
    product: str
    aspect: str
    neg_share: float
    baseline: float
    negative: int
    mentions: int

    def describe(self) -> str:
        who = f"{self.product} / " if self.product else ""
        return (f"week of {self.week}: {who}{self.aspect} negative share "
                f"{self.neg_share:.0%} vs {self.baseline:.0%} baseline "
                f"({self.negative} of {self.mentions} mentions)")


def weekly(results: list[ClauseResult], by_product: bool = False) -> list[TrendRow]:
    counts: dict[tuple[date, str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for r in results:
        key = (week_start(r.date), r.product if by_product else "", r.aspect)
        counts[key][("positive", "negative", "neutral").index(r.label)] += 1
    rows = [TrendRow(w, p, a, sum(c), c[0], c[1], c[2]) for (w, p, a), c in counts.items()]
    return sorted(rows, key=lambda t: (t.week, t.product, t.aspect))


def alerts(rows: list[TrendRow], min_negative: int = 5, jump: float = 0.20,
           baseline_weeks: int = 3, min_baseline_mentions: int = 3) -> list[Alert]:
    """Flag a week whose negative share jumps over the mean of the previous weeks.

    Weeks with fewer than min_baseline_mentions mentions don't count towards the baseline,
    and an alert needs at least min_negative negative mentions, so one angry review in a
    quiet week can't trigger it.
    """
    series: dict[tuple[str, str], list[TrendRow]] = defaultdict(list)
    for row in rows:
        series[(row.product, row.aspect)].append(row)
    out: list[Alert] = []
    for (product, aspect), items in series.items():
        items.sort(key=lambda t: t.week)
        for i, row in enumerate(items):
            history = [t for t in items[:i] if t.mentions >= min_baseline_mentions][-baseline_weeks:]
            if not history or row.negative < min_negative:
                continue
            baseline = sum(t.neg_share for t in history) / len(history)
            if row.neg_share - baseline >= jump:
                out.append(Alert(row.week, product, aspect, row.neg_share, round(baseline, 3),
                                 row.negative, row.mentions))
    return sorted(out, key=lambda a: (a.week, a.product, a.aspect))
