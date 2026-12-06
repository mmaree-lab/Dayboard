"""Brent crude from FRED (series DCOILBRENTEU, daily spot price published by the U.S. EIA). No API key.

UNVERIFIED URL: the endpoint below is the standard FRED CSV download. It was not reachable from the build
environment, so the first GitHub Actions run must confirm it. The parser accepts both header styles FRED has used
('DATE' and 'observation_date') and skips the '.' placeholders for holidays.
"""
import csv
import io
import urllib.request
from datetime import date
from ..models import Record, ValidationError

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU"
SOURCE = "U.S. EIA via FRED (DCOILBRENTEU, daily spot)"
TIMEOUT_S = 20


def parse_fred_csv(text: str, url: str = URL, since: date | None = None) -> list[Record]:
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if not header or len(header) < 2 or header[0].strip().lower() not in ("date", "observation_date"):
        raise ValidationError(f"FRED: unexpected header {header!r}")
    out = []
    for row in reader:
        if len(row) < 2 or row[1].strip() in ("", "."):
            continue  # holiday or missing observation
        as_of = date.fromisoformat(row[0].strip())
        if since and as_of < since:
            continue
        out.append(Record(kind="brent", key="brent_settle", value=float(row[1]), unit="USD/bbl",
                          as_of=as_of, source_name=SOURCE, source_url=url,
                          extra={"note": "EIA daily spot via FRED; published with a lag"}))
    if not out:
        raise ValidationError("FRED: no usable observations")
    return out


def fetch_brent(since: date | None = None) -> list[Record]:
    req = urllib.request.Request(URL, headers={"User-Agent": "Dayboard/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        if resp.status != 200:
            raise ValidationError(f"FRED: HTTP {resp.status}")
        return parse_fred_csv(resp.read().decode("utf-8"), URL, since)
