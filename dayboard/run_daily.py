"""Daily job. Order: validate -> compare to last value -> publish, or hold for review. Never overwrites
a good value with a bad one. Writes data/dayboard.json and data/status.json."""
import json
import logging
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .models import Record, ValidationError
from .validate import check_value, check_move
from . import store

log = logging.getLogger("dayboard")


def process(con, records: list[Record]) -> dict:
    report = {"published": 0, "held": [], "rejected": []}
    for rec in records:
        try:
            check_value(rec)
        except ValidationError as e:
            report["rejected"].append(str(e))
            log.error("rejected: %s", e)
            continue
        latest = store.last_date(con, rec.kind, rec.key)
        if latest is None or rec.as_of <= latest:
            # First load of a series (no baseline yet), or a backfill older than what we hold:
            # store it; the move check only guards new day-over-day changes.
            # History backfill: already older than what we hold, so it is not a new move to review.
            store.upsert(con, rec)
            report["published"] += 1
            continue
        prev = store.last_value(con, rec.kind, rec.key)
        if check_move(rec, prev):
            store.hold_for_review(con, rec, f"move from {prev} to {rec.value} exceeds limit")
            report["held"].append(rec.key)
            continue
        store.upsert(con, rec)
        report["published"] += 1
    return report


def run(records: list[Record], db="data/dayboard.db", out="data/dayboard.json") -> dict:
    con = store.connect(db)
    report = process(con, records)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = {"ok": not report["rejected"], "last_run": now, **report}
    store.export_json(con, out, now, status)
    Path("data/status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    return status


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Real fetchers are wired here in production. Exit non-zero if nothing was published, so CI alerts.
    from .fetch_all import fetch_all
    from .manual_fuel import load_manual_fuel
    records = fetch_all() + load_manual_fuel()
    status = run(records)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    sys.exit(0 if status["published"] > 0 else 1)
