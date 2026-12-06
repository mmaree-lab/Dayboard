"""Collects records from all sources. Each source is isolated: one failing source does not block others.
Network calls are intentionally minimal here; the parsing logic is tested offline in tests/."""
import logging
from .models import Record

log = logging.getLogger("dayboard.fetch")


def fetch_all() -> list[Record]:
    records: list[Record] = []
    for name, fn in [("fuel", _fuel), ("metals", _metals), ("oil", _oil)]:
        try:
            records += fn()
        except Exception as e:  # keep going; the last good value stays in the store
            log.error("source %s failed: %s", name, e)
    return records


def _fuel() -> list[Record]:
    raise NotImplementedError("needs the live announcement text; run offline with fixtures")


def _metals() -> list[Record]:
    from .sources.goldapi import fetch_gold_and_silver
    return fetch_gold_and_silver()


def _oil() -> list[Record]:
    from datetime import date, timedelta
    from .sources.fred import fetch_brent
    return fetch_brent(since=date.today() - timedelta(days=120))
