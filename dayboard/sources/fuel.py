"""Fuel prices from the monthly announcement.

Two layouts are supported, both seen in published announcements:
  - table rows:  "| Super 98 | AED 4.16 | AED 3.28 | 21% |"  -> column picks which number is the NEW price
  - prose lines: "Super 98: Dh3.28, from Dh4.16 in November"  -> the first price after the label is the NEW price

Each grade must match exactly one line, otherwise the whole announcement is rejected (safer than guessing).
"""
import re
from datetime import date
from ..models import Record, ValidationError

GRADES = {
    "super98": r"Super\s*98",
    "special95": r"Special\s*95",
    "eplus91": r"E-?\s*Plus\s*91",
    "diesel": r"Diesel",
}
SOURCE = "UAE Gasoline and Diesel Prices Follow-up Committee (via WAM)"
NUM = re.compile(r"\d+\.\d{2}")


def _prices_in_line(line: str, layout: str, column: int) -> list[float]:
    if layout == "table":
        cells = [c for c in line.split("|") if NUM.search(c)]
        return [float(NUM.search(c).group()) for c in cells]
    return [float(n) for n in NUM.findall(line)]


def parse_announcement(text: str, effective: date, url: str, layout: str = "prose",
                       new_price_column: int = 1) -> list[Record]:
    records = []
    for key, pattern in GRADES.items():
        rx = re.compile(pattern, re.IGNORECASE)
        lines = [ln for ln in text.splitlines() if rx.search(ln)]
        if len(lines) != 1:
            raise ValidationError(f"fuel {key}: expected 1 line, found {len(lines)}")
        prices = _prices_in_line(lines[0], layout, new_price_column)
        if layout == "table":
            if len(prices) < 2:
                raise ValidationError(f"fuel {key}: table row has fewer than 2 prices")
            value = prices[new_price_column]
        else:
            if not prices:
                raise ValidationError(f"fuel {key}: no price on the line")
            value = prices[0]
        # The same announcement also gives the previous month's price, needed for the change %.
        if layout == "table":
            previous = prices[1 - new_price_column]
        else:
            previous = prices[1] if len(prices) > 1 else None
        records.append(Record(kind="fuel", key=key, value=value, unit="AED/litre",
                              as_of=effective, source_name=SOURCE, source_url=url,
                              extra={"previous_price": previous}))
    return records
