"""goldapi.io connector for gold (XAU) and silver (XAG), priced directly in AED.

Endpoint:  GET https://www.goldapi.io/api/{METAL}/{CURRENCY}   header: x-access-token: <key>
Requests per run: 2 (XAU and XAG). At one run per day that is about 60 a month, inside the free quota.

Important: goldapi returns INTERNATIONAL SPOT converted to AED. It is not the Dubai retail rate
(Dubai shops add a premium and quote per gram on their own schedule). Records are labelled accordingly.
"""
import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from ..models import Record, ValidationError

BASE = "https://www.goldapi.io/api"
TROY_OZ_G = 31.1035
SOURCE = "goldapi.io (international spot, AED)"
TIMEOUT_S = 15


def _get(metal: str, currency: str = "AED", key: str | None = None) -> dict:
    key = key or os.environ.get("GOLDAPI_KEY")
    if not key:
        raise ValidationError("GOLDAPI_KEY is not set")
    req = urllib.request.Request(f"{BASE}/{metal}/{currency}",
                                 headers={"x-access-token": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            if resp.status != 200:
                raise ValidationError(f"goldapi {metal}: HTTP {resp.status}")
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # 401 = bad key, 429 = quota reached. Never log the key itself.
        raise ValidationError(f"goldapi {metal}: HTTP {e.code}") from None


def parse_gold(payload: dict, url: str) -> list[Record]:
    """Turn a goldapi XAU/AED response into per-gram records for each karat."""
    try:
        as_of = _as_of(payload)
        out = []
        for karat in ("24", "22", "21", "18"):
            value = float(payload[f"price_gram_{karat}k"])
            out.append(Record(kind="gold", key=f"gold{karat}", value=round(value, 2), unit="AED/gram",
                              as_of=as_of, source_name=SOURCE, source_url=url,
                              extra={"basis": "international spot, not Dubai retail"}))
        out.append(Record(kind="gold_oz", key="xau_oz", value=float(payload["price"]), unit="AED/oz",
                          as_of=as_of, source_name=SOURCE, source_url=url))
        return out
    except (KeyError, TypeError, ValueError) as e:
        raise ValidationError(f"goldapi XAU: unexpected response shape ({e})") from None


def parse_silver(payload: dict, url: str) -> list[Record]:
    """Silver per gram = price per troy ounce / 31.1035. Derived here, so labelled as derived."""
    try:
        as_of = _as_of(payload)
        per_oz = float(payload["price"])
        return [Record(kind="silver", key="silver", value=round(per_oz / TROY_OZ_G, 2), unit="AED/gram",
                       as_of=as_of, source_name=SOURCE, source_url=url,
                       extra={"derived_from": "price per oz / 31.1035", "oz_price_aed": per_oz})]
    except (KeyError, TypeError, ValueError) as e:
        raise ValidationError(f"goldapi XAG: unexpected response shape ({e})") from None


def _as_of(payload: dict) -> date:
    ts = payload.get("timestamp")
    if ts is None:
        return datetime.now(timezone.utc).date()
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).date()


def fetch_gold_and_silver(key: str | None = None) -> list[Record]:
    gold_url = f"{BASE}/XAU/AED"
    silver_url = f"{BASE}/XAG/AED"
    return parse_gold(_get("XAU", key=key), gold_url) + parse_silver(_get("XAG", key=key), silver_url)
