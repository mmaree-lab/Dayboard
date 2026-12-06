"""Public holidays. Fixed dates are auto-accepted; Hijri-calendar holidays are always stored as 'expected'
until the official announcement is recorded by a human (status flag), because they depend on moon sighting."""
from datetime import date
from ..models import Record

FIXED = {"new_year": (1, 1)}
SOURCE = "UAE Cabinet public holidays list / FAHR"


def holiday_record(key: str, on: date, url: str, confirmed: bool) -> Record:
    return Record(kind="holiday", key=key, value=None, unit="date", as_of=on,
                  source_name=SOURCE, source_url=url,
                  extra={"status": "confirmed" if confirmed else "expected"})
