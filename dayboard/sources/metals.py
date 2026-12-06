"""Gold and silver.

Spot prices (USD/oz) come from a licensed market-data API (configured by env var METALS_API_KEY).
Dubai 24K retail is read from the Dubai Jewellery Group figure published in the daily market report.
Silver AED/gram is derived, never scraped, so it is always labelled as an estimate.
"""
from datetime import date
from ..models import Record

TROY_OZ_G = 31.1035
AED_PER_USD = 3.6725  # official peg
SOURCE_SPOT = "Spot metals price feed"


def silver_aed_per_gram(usd_per_oz: float) -> float:
    return usd_per_oz / TROY_OZ_G * AED_PER_USD


def spot_records(xau_usd: float, xag_usd: float, as_of: date, url: str) -> list[Record]:
    return [
        Record(kind="gold", key="xau_spot", value=xau_usd, unit="USD/oz", as_of=as_of,
               source_name=SOURCE_SPOT, source_url=url),
        Record(kind="silver", key="xag_spot", value=xag_usd, unit="USD/oz", as_of=as_of,
               source_name=SOURCE_SPOT, source_url=url,
               extra={"aed_per_gram_estimate": round(silver_aed_per_gram(xag_usd), 2)}),
    ]
