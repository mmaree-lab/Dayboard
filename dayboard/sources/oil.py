"""Brent crude.

Preferred source: U.S. EIA open-data API (free key, EIA_API_KEY), series for Brent spot (RBRTE, daily).
The EIA is an official government statistics agency, so it is the default. Settlement data from
exchange feeds can be added as a second source to cross-check.
"""
from datetime import date
from ..models import Record

EIA_SERIES = "RBRTE"  # Europe Brent spot price FOB, daily
SOURCE = "U.S. Energy Information Administration (EIA)"


def brent_record(value_usd_bbl: float, as_of: date, url: str) -> Record:
    return Record(kind="brent", key="brent_spot", value=value_usd_bbl, unit="USD/bbl",
                  as_of=as_of, source_name=SOURCE, source_url=url)
