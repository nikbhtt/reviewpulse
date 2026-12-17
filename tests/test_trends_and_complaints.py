from datetime import date, timedelta

from reviewpulse.analyze import ClauseResult
from reviewpulse.complaints import top_complaints
from reviewpulse.trends import alerts, week_start, weekly

MON = date(2026, 11, 2)


def mention(i, week, label, aspect="delivery", clause="Delivery was late"):
    return ClauseResult(f"R{i}", MON + timedelta(days=7 * week + 2), "", aspect, clause, label,
                        0.0, "lexicon", ())


def series(neg_per_week, total=10):
    out, n = [], 0
    for week, neg in enumerate(neg_per_week):
        for k in range(total):
            n += 1
            out.append(mention(n, week, "negative" if k < neg else "positive"))
    return out


def test_week_start_is_monday():
    assert week_start(date(2026, 11, 8)) == MON


def test_jump_over_baseline_alerts_once_per_week():
    rows = weekly(series([1, 2, 1, 7]))
    found = alerts(rows)
    assert [(a.week, a.aspect, a.negative) for a in found] == [(MON + timedelta(days=21), "delivery", 7)]
    assert abs(found[0].baseline - 0.133) < 0.001


def test_small_or_steady_counts_do_not_alert():
    assert alerts(weekly(series([0, 0, 4], total=5))) == []  # 4 negatives < min_negative
    assert alerts(weekly(series([5, 5, 5, 5]))) == []  # high but steady


def test_complaints_group_by_reviews_and_skip_repeats():
    res = [mention(i, 0, "negative", "packaging", "The box was crushed in transit") for i in range(4)]
    res += [mention(10 + i, 0, "negative", "packaging", "Packaging was torn") for i in range(3)]
    res += [mention(20, 0, "positive", "packaging", "The box was crushed but fine")]
    top = top_complaints(res)["packaging"]
    assert [(c.phrase, c.reviews) for c in top] == [("box crushed", 4), ("packaging torn", 3)]
