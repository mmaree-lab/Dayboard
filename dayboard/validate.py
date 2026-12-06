"""Sanity checks. A record that fails is rejected and the app keeps the last good value."""
from datetime import date
from .models import Record, ValidationError

# Plausible bounds (AED/litre, AED/gram, USD/oz, USD/bbl). Wide on purpose; they catch parse errors, not market moves.
BOUNDS = {
    "fuel": (1.0, 10.0),
    "gold": (100.0, 2000.0),
    "silver": (0.5, 100.0),
    "brent": (5.0, 400.0),
    "gold_oz": (1000.0, 100000.0),  # AED per troy ounce
}
# Max day-over-day move before we refuse to auto-publish (a human must confirm).
MAX_DAILY_MOVE = {"gold": 0.08, "gold_oz": 0.08, "silver": 0.12, "brent": 0.15, "fuel": 0.30}


def check_value(rec: Record) -> None:
    if rec.value is None:
        raise ValidationError(f"{rec.key}: missing value")
    lo, hi = BOUNDS[rec.kind]
    if not (lo <= rec.value <= hi):
        raise ValidationError(f"{rec.key}: {rec.value} outside [{lo}, {hi}] for {rec.kind}")
    if not rec.source_url.startswith("https://"):
        raise ValidationError(f"{rec.key}: source must be https")
    if rec.as_of > date.today():
        raise ValidationError(f"{rec.key}: as_of {rec.as_of} is in the future")


def check_move(rec: Record, previous: float | None) -> bool:
    """Return True if the move is large enough to need manual confirmation."""
    if previous is None or previous == 0:
        return False
    move = abs(rec.value - previous) / previous
    return move > MAX_DAILY_MOVE.get(rec.kind, 0.1)
