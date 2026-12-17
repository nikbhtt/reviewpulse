# reviewpulse

Turn a pile of product reviews into a weekly answer to "what are customers unhappy about, and did it just get worse?" Each review is split into clauses, each clause is tagged with the aspect it talks about (delivery, price, quality, packaging, service, size) and its sentiment, and the results roll up into a weekly trend table, jump alerts and the top complaint phrases with example review ids.

**The problem.** A star rating says *that* a customer is unhappy, not *why*. "Love the bottle but delivery took ten days" is a 4-star review with a delivery complaint inside it. When a shop switches courier or raises a price, the reviews change within a week, but the average rating barely moves and nobody reads 300 reviews to find out. Generic sentiment tools score the whole review, so the delivery problem and the product praise cancel out.

**What reviewpulse does**
- Loads a CSV with `id, date, rating, text` and an optional `product` column (exit code 2 with a clear message on missing columns, duplicate ids, bad dates or ratings).
- Splits reviews into clauses on sentences and contrast words ("but", "however"). A comma or "and" only splits when both sides name an aspect, so "fast and polite" stays together.
- Scores each clause per aspect with a lexicon that handles:
  - negation ("wasn't fast" is negative, "not bad" is mildly positive);
  - intensifiers ("very slow" counts more than "slow");
  - phrases ("never arrived", "no reply", "value for money");
  - words that change meaning by aspect: "cheap" is good for price and bad for quality.
- Trains a small TF-IDF + logistic regression clause model on the shop's **own star ratings** (single-clause reviews rated 1-2 or 4-5). It is only asked when the lexicon finds no sentiment words, for clauses like "the parcel took nine days to show up".
- Falls back to the star rating only when the review mentions a single aspect. Every row records which source decided it: `lexicon`, `model`, `rating` or `none`.
- Builds a weekly table per aspect (optionally per product) and alerts when a week's negative share jumps 20 points over the mean of the previous three weeks, with at least 5 negative mentions.
- Lists the top complaint phrases per aspect, counted by distinct reviews. Near-identical phrases from the same reviews are merged.

## Quick start

```bash
pip install -e .[dev]
python examples/build_example.py     # synthetic 6-week export + ground truth
reviewpulse examples/reviews.csv
reviewpulse examples/reviews.csv --by-product --min-negative 3 --trend-csv weekly.csv
reviewpulse examples/reviews.csv --format json --out report.json
```

The example has two planted problems: from week 4 the shop changes courier, and from week 5 the steel bottle's price goes up. Output:

```
reviewpulse: 270 reviews, 389 aspect mentions (clause model trained on 158 rated reviews)

aspect     mentions   pos   neg    net
size              8     5     3  +0.25
delivery        131    80    43  +0.28
price           101    74    27  +0.47
...
Alerts (3):
  - week of 2026-11-16: delivery negative share 65% vs 13% baseline (11 of 17 mentions)
  - week of 2026-11-23: delivery negative share 53% vs 27% baseline (9 of 17 mentions)
  - week of 2026-11-23: price negative share 44% vs 19% baseline (11 of 25 mentions)

Top complaints:
  delivery: "shipping slow" (9 reviews, ...); "courier left" (8 reviews, ...); "never arrived" (8 reviews, ...)
  price: "costly compared" (8 reviews, ...); "latest price" (7 reviews, ...); "not worth" (6 reviews, ...)
```

With `--by-product --min-negative 3` the price alert is pinned to the product: `Steel Bottle / price negative share 73% vs 10% baseline (11 of 15 mentions)`.

## How good is it?

`python examples/evaluate.py` scores the analysis against the generator's ground truth (381 aspect mentions):

| | aspect recall | aspect precision | label accuracy | left neutral |
| --- | --- | --- | --- | --- |
| lexicon + rating fallback | 1.000 | 1.000 | 0.971 | 11 |
| plus ratings-trained model | 1.000 | 1.000 | 0.982 | 7 |

The reviews are built from templates, so these numbers are a sanity check of the pipeline, not a claim about real-world accuracy. The 7 misses are all "got a replacement within two days" inside two-aspect reviews: there is no sentiment word, the rating can't be used, and the model isn't confident enough. Before relying on it, label 100 of your own reviews and run the same comparison.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--format text\|json` | text | report format |
| `--out FILE` | stdout | where to write the report |
| `--trend-csv FILE` | | weekly table: week, product, aspect, mentions, positive, negative, neutral, net, neg_share |
| `--by-product` | off | trend and alert per product |
| `--no-model` | off | lexicon and rating fallback only |
| `--min-negative N` | 5 | negative mentions a week needs before it can alert |
| `--jump X` | 0.20 | rise in negative share over baseline that alerts |

## Design choices

- **Clauses, not reviews.** Mixed reviews are the useful ones. Splitting on contrast words keeps "love it but delivery was late" from averaging out to nothing.
- **Wording beats stars.** A 5-star review that says delivery was late is still a delivery complaint, so the rating is the last resort, and only when the review is about one thing.
- **The model learns from your ratings, not from a generic corpus.** Shops have their own vocabulary ("took nine days", "came without the lid"). Single-clause rated reviews are free training labels, and the model needs at least 15 of each class or it isn't used.
- **Alerts on jumps, not levels.** An aspect that is always a bit negative shouldn't page anyone. A week that's 20 points worse than its recent baseline should, and thin weeks don't count towards the baseline.
- **Explainable rows.** Every mention keeps its clause, cue words and decision source, so a complaint in the report can be traced back to the review that said it.
- **Plain data lexicon.** Aspects, cue words and phrases live in `reviewpulse/lexicon.py`, so a team can add "battery" or "spice level" without touching the logic.

## Tests

```bash
pytest -q
```

16 tests cover clause splitting, negation and aspect-specific polarity, decision order (wording, model, rating), the model's minimum-data rule, alert thresholds, complaint de-duplication, input validation, the CLI, and the end-to-end accuracy and planted alerts on the synthetic export. CI runs them on Python 3.10 and 3.12.

## Limits

- English only, and the lexicon is hand-written for e-commerce. New domains need new aspect words.
- Sarcasm ("great, another week of waiting") will be read literally.
- Alerts need volume: with fewer than about 10 mentions per aspect per week, use `--min-negative 3` and read the trend table rather than trusting single alerts.

## License

MIT
