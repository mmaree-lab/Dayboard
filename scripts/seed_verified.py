"""Builds the database from figures checked by hand against published sources (4-5 Dec 2026).
Every value goes through the same validation and move checks as the daily job.
Use only until the live connectors run successfully on their own."""
import json, os, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dayboard.models import Record
from dayboard import run_daily, store
from dayboard.sources.metals import silver_aed_per_gram
from dayboard.sources.fuel import SOURCE as FUEL_SRC

KH = "https://www.khaleejtimes.com/business/"
WAM = "https://www.wam.ae/en/article/c3ilgt6-uae-petrol-diesel-prices-for-december-2026"
MS = "https://www.morningstar.com/news/dow-jones/"
PEG = 3.6725

def gold(karat, v, d, url):
    return Record(kind="gold", key=f"gold{karat}", value=v, unit="AED/gram", as_of=d, source_name="Dubai Jewellery Group (Dubai retail, open rate) via Khaleej Times", source_url=url, extra={"basis": "Dubai retail, market-open rate"})

def silver(usd_oz, d, url):
    return Record(kind="silver", key="silver", value=round(silver_aed_per_gram(usd_oz), 2), unit="AED/gram", as_of=d, source_name="Spot silver (USD) via Khaleej Times, converted to AED", source_url=url, extra={"derived_from": f"{usd_oz} USD/oz spot", "basis": "derived"})

def goldoz(usd_oz, d, url):
    return Record(kind="gold_oz", key="xau_oz", value=round(usd_oz * PEG, 2), unit="AED/oz", as_of=d, source_name="Spot gold (USD) via Khaleej Times, converted to AED", source_url=url, extra={"derived_from": f"{usd_oz} USD/oz spot", "basis": "derived"})

def fuel(key, dec, nov):
    return Record(kind="fuel", key=key, value=dec, unit="AED/litre", as_of=date(2026,12,1), source_name=FUEL_SRC, source_url=WAM, extra={"previous_price": nov})

def brent(v, d, url):
    return Record(kind="brent", key="brent_settle", value=v, unit="USD/bbl", as_of=d, source_name="ICE front-month Brent settlement via Dow Jones", source_url=url, extra={"basis": "futures settlement, not spot"})

RECS = [
 # gold history, Dubai retail open rates (24K); other karats on the latest day
 gold("24", 448.75, date(2026,11,19), KH.replace("business/","markets/")+"gold-price-in-dubai-drops-below-dh450-for-first-time-in-2026"),
 gold("24", 434.75, date(2026,11,23), KH+"dubai-gold-prices-recover-24k-jumps-over-dh8-per-gram"),
 gold("24", 438.00, date(2026,11,27), KH+"dubai-gold-prices-jump-dh8-per-gram-recover-dh15-in-a-week"),
 gold("24", 438.50, date(2026,12,1), KH+"dubai-gold-prices-edge-higher-as-investors-await-us-jobs-data"),
 gold("24", 440.25, date(2026,12,3), KH+"dubai-gold-prices-dip-after-dh6-jump-as-investors-await-us-jobs-data"),
 gold("24", 442.75, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 gold("22", 410.00, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 gold("21", 393.00, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 gold("18", 337.00, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 goldoz(3670.0, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 silver(43.48, date(2026,12,1), KH+"dubai-gold-prices-edge-higher-as-investors-await-us-jobs-data"),
 silver(44.16, date(2026,12,4), KH+"dubai-gold-prices-plunge-dh9-per-gram-after-hitting-two-week-high"),
 brent(94.79, date(2026,12,1), MS+"202612017041/front-month-ice-brent-crude-rose-481-to-settle-at-9479-data-talk"),
 brent(95.33, date(2026,12,2), MS+"202612026658/front-month-ice-brent-crude-rose-057-to-settle-at-9533-data-talk"),
 brent(92.94, date(2026,12,3), MS+"202612038028/front-month-ice-brent-crude-fell-251-to-settle-at-9294-data-talk"),
 fuel("super98", 3.28, 4.16), fuel("special95", 3.16, 4.04), fuel("eplus91", 3.09, 3.97), fuel("diesel", 4.24, 4.75),
]

if __name__ == "__main__":
    db = "data/dayboard.db"
    Path(db).unlink(missing_ok=True)
    recs = sorted(RECS, key=lambda r: r.as_of)
    status = run_daily.run(recs, db=db, out="data/dayboard.json")
    print({k: status[k] for k in ("ok","published","held","rejected")})
    sys.exit(0 if status["ok"] else 1)
