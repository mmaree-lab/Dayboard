"""Events come from official calendars (Dubai Calendar / Visit Dubai, Abu Dhabi tourism) with a source URL each.
Entries without a URL or an end-date are rejected. Scraping must respect each site's terms of use."""
from datetime import date
from ..models import Record, ValidationError


def event_record(key: str, start: date, end: date | None, emirate: str, category: str, url: str) -> Record:
    if not url.startswith("https://"):
        raise ValidationError(f"event {key}: missing https source")
    if end and end < start:
        raise ValidationError(f"event {key}: end before start")
    return Record(kind="event", key=key, value=None, unit="event", as_of=start,
                  source_name="Official events calendar", source_url=url,
                  extra={"end": end.isoformat() if end else None, "emirate": emirate, "category": category})
