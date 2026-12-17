from datetime import date

from reviewpulse.analyze import analyze
from reviewpulse.model import train_from_ratings
from reviewpulse.reviews import Review


def r(i, text, rating):
    return Review(id=f"R{i}", date=date(2026, 11, 2), rating=rating, text=text)


def test_wording_beats_the_star_rating():
    # A 5-star review that says delivery was late is still a delivery complaint.
    res = analyze([r(1, "Delivery was late but I love it", 5)])
    assert [(x.aspect, x.label, x.source) for x in res] == [("delivery", "negative", "lexicon")]


def test_rating_only_labels_a_single_mention():
    single = analyze([r(1, "The parcel took nine days to show up.", 1)])
    assert (single[0].label, single[0].source) == ("negative", "rating")
    double = analyze([r(2, "The parcel took nine days. The box was a different colour.", 1)])
    assert {x.label for x in double} == {"neutral"}
    assert {x.source for x in double} == {"none"}


def test_model_needs_enough_ratings_and_then_fills_gaps():
    few = [r(i, "Delivery was fast.", 5) for i in range(5)]
    assert train_from_ratings(few) is None

    data = []
    for i in range(20):
        data.append(r(i, "The parcel took nine days to show up.", 1))
        data.append(r(100 + i, "The parcel showed up the next morning.", 5))
    model = train_from_ratings(data)
    assert model is not None and model.n_train == 40
    # Two mentions, so the rating can't decide; the model labels the implicit clause.
    res = analyze([r(999, "The parcel took nine days to show up. Price is fair.", 3)], model=model)
    by_aspect = {x.aspect: x for x in res}
    assert (by_aspect["delivery"].label, by_aspect["delivery"].source) == ("negative", "model")
    assert by_aspect["price"].source == "lexicon"
