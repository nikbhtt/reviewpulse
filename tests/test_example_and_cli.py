import json

from reviewpulse.analyze import analyze
from reviewpulse.cli import main
from reviewpulse.model import train_from_ratings
from reviewpulse.reviews import load_csv
from reviewpulse.trends import alerts, weekly


def test_accuracy_on_the_synthetic_story(example, evaluate):
    reviews_csv, truth_csv = example
    lex = evaluate(reviews_csv, truth_csv, use_model=False)
    both = evaluate(reviews_csv, truth_csv, use_model=True)
    assert lex["aspect_recall"] == 1.0 and lex["aspect_precision"] == 1.0
    assert lex["label_accuracy"] >= 0.95
    assert both["label_accuracy"] >= lex["label_accuracy"]
    assert both["neutral"] < lex["neutral"]


def test_both_planted_problems_are_found(example):
    reviews = load_csv(example[0])
    results = analyze(reviews, model=train_from_ratings(reviews))
    overall = alerts(weekly(results))
    assert overall[0].aspect == "delivery" and overall[0].week.isoformat() == "2026-11-16"
    per_product = alerts(weekly(results, by_product=True), min_negative=3)
    assert any(a.product == "Steel Bottle" and a.aspect == "price" for a in per_product)


def test_cli_json_and_trend_csv(example, tmp_path, capsys):
    trend = tmp_path / "trend.csv"
    assert main([str(example[0]), "--format", "json", "--trend-csv", str(trend)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["reviews"] == 270 and data["alerts"]
    assert set(data["sources"]) <= {"lexicon", "model", "rating", "none"}
    assert trend.read_text().splitlines()[0].startswith("week,product,aspect,mentions")


def test_cli_rejects_bad_input(tmp_path, capsys):
    bad = tmp_path / "bad.csv"
    bad.write_text("id,date,text\n1,2026-11-02,ok\n")
    assert main([str(bad)]) == 2
    assert "missing column(s): rating" in capsys.readouterr().err
    dup = tmp_path / "dup.csv"
    dup.write_text("id,date,rating,text\n1,2026-11-02,5,a\n1,2026-11-03,4,b\n")
    assert main([str(dup)]) == 2
    rating = tmp_path / "rating.csv"
    rating.write_text("id,date,rating,text\n1,2026-11-02,9,a\n")
    assert main([str(rating)]) == 2
    assert main([str(dup), "--jump", "2"]) == 2
