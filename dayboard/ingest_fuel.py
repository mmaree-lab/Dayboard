"""Monthly fuel ingestion. A person saves the official announcement text and runs:

    python -m dayboard.ingest_fuel path/to/announcement.txt https://official.url --effective 2026-12-01 --layout table

Why manual: fuel is announced once a month and the wording varies, so a human checks the text and the link first.
The parser refuses anything ambiguous, and the normal validation and move checks still apply.
"""
import argparse
from datetime import date
from pathlib import Path

from .sources.fuel import parse_announcement
from .models import ValidationError
from .run_daily import run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("text_file")
    ap.add_argument("url")
    ap.add_argument("--effective", required=True, help="YYYY-MM-DD the prices apply from")
    ap.add_argument("--layout", choices=["table", "prose"], default="prose")
    ap.add_argument("--new-column", type=int, default=1, help="table only: index of the NEW price column")
    a = ap.parse_args()
    try:
        recs = parse_announcement(Path(a.text_file).read_text(encoding="utf-8"),
                                  date.fromisoformat(a.effective), a.url, a.layout, a.new_column)
    except ValidationError as e:
        print(f"REJECTED: {e}")
        return 1
    status = run(recs)
    print(f"published {status['published']}, held {status['held']}, rejected {status['rejected']}")
    return 0 if status["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
