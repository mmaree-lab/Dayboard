from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timezone
from typing import Optional


@dataclass
class Record:
    """One verified data point with its provenance."""
    kind: str                 # "fuel" | "gold" | "silver" | "brent" | "holiday" | "event"
    key: str                  # e.g. "super98", "gold24", "dubai_fuel"
    value: Optional[float]    # numeric value (None for holiday/event records)
    unit: str                 # "AED/litre", "AED/gram", "USD/oz", "USD/bbl"
    as_of: date               # date the value applies to
    source_name: str          # e.g. "Ministry of Energy (via WAM)"
    source_url: str
    fetched_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["as_of"] = self.as_of.isoformat()
        return d


class ValidationError(Exception):
    pass
