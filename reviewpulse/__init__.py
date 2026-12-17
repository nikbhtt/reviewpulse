"""reviewpulse: aspect-based sentiment, weekly trends and top complaints for product reviews."""

from .analyze import ClauseResult, analyze
from .reviews import Review, load_csv

__all__ = ["ClauseResult", "Review", "analyze", "load_csv"]
__version__ = "0.1.0"
