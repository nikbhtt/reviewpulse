"""Aspect keywords and sentiment words.

Kept as plain data so a team can extend it for its own catalogue without touching code.
"""

from __future__ import annotations

# Each aspect lists exact words and prefixes ("deliver*" matches delivered, delivery).
ASPECTS: dict[str, list[str]] = {
    "delivery": ["deliver*", "shipping", "shipped", "ship", "courier", "arriv*", "dispatch*",
                 "tracking", "parcel", "doorstep"],
    "price": ["price*", "pricing", "expensive", "overpriced", "cost*", "value", "money",
              "worth", "afford*", "discount*"],
    "quality": ["quality", "material*", "stitch*", "durab*", "build", "fabric", "defect*",
                "finish", "handle", "zip*", "strap*", "lid"],
    "packaging": ["packag*", "packed", "packing", "box", "wrap*", "seal*"],
    "service": ["support", "service", "refund*", "return*", "replacement", "agent", "helpline",
                "replied", "reply", "complaint"],
    "size": ["size*", "sizing", "fit", "fits", "fitting", "tight", "loose"],
}

POSITIVE = {
    "good", "great", "excellent", "amazing", "love", "loved", "perfect", "fast", "quick",
    "quickly", "helpful", "happy", "nice", "sturdy", "solid", "fine", "reasonable", "fair",
    "affordable", "worth", "premium", "neat", "safe", "intact", "polite", "resolved", "early",
    "recommend", "comfortable", "smooth", "best", "superb", "on-time", "ontime",
}
NEGATIVE = {
    "bad", "poor", "terrible", "awful", "late", "delayed", "slow", "broken", "broke", "damaged",
    "crushed", "torn", "flimsy", "rude", "useless", "worst", "hate", "disappointed",
    "disappointing", "expensive", "overpriced", "costly", "defective", "missing", "lost",
    "wrong", "unhelpful", "ignored", "refused", "cheaply", "faded", "ripped", "leaking",
    "tight", "loose", "small", "waste", "hike", "doubled", "pricier",
}

# Phrases scored as a unit before single words (negation is already inside them).
NEGATIVE_PHRASES = [
    "never arrived", "never came", "never delivered", "not delivered", "not received",
    "no reply", "no response", "no refund", "still waiting", "fell apart", "came apart",
    "not worth",
]
POSITIVE_PHRASES = ["worth every", "value for money", "on time", "as described", "true to size"]

# Words whose polarity depends on the aspect they describe.
ASPECT_POLARITY: dict[str, dict[str, int]] = {
    "price": {"cheap": 1, "cheaper": 1, "low": 1, "high": -1, "higher": -1, "steep": -1},
    "quality": {"cheap": -1, "thin": -1, "solid": 1},
    "delivery": {"early": 1, "days": 0},
    "size": {"small": -1, "big": -1, "perfectly": 1, "true": 1},
}

NEGATORS = {"not", "no", "never", "hardly", "barely", "isnt", "wasnt", "arent", "werent",
            "dont", "doesnt", "didnt", "cant", "couldnt", "wont", "nothing", "without"}
INTENSIFIERS = {"very": 1.5, "really": 1.4, "extremely": 1.8, "super": 1.5, "so": 1.3,
                "totally": 1.5, "completely": 1.5, "absolutely": 1.6, "too": 1.3, "quite": 1.2}

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "was", "were", "are", "be", "been", "it", "its",
    "this", "that", "of", "to", "for", "in", "on", "at", "with", "my", "me", "i", "we", "our",
    "you", "your", "they", "them", "their", "had", "has", "have", "very", "so", "just", "also",
    "too", "after", "before", "from", "by", "as", "all", "again", "will", "would", "did", "do",
    "even", "than", "then", "there", "here", "what", "which", "when", "only", "really", "got",
}
