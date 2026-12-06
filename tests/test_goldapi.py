import json
import pytest
from datetime import date
from dayboard.models import ValidationError
from dayboard.sources import goldapi
from dayboard.validate import check_value

URL = "https://www.goldapi.io/api/XAU/AED"

# Response shape per goldapi documentation (field names are verified on the first live run, see notes).
GOLD_PAYLOAD = {
    "timestamp": 1764806400,  # 2025-12-04 00:00 UTC, fixture date only
    "metal": "XAU", "currency": "AED", "price": 13475.6,
    "price_gram_24k": 433.3, "price_gram_22k": 397.2, "price_gram_21k": 379.1, "price_gram_18k": 325.0,
}
SILVER_PAYLOAD = {"timestamp": 1764806400, "metal": "XAG", "currency": "AED", "price": 162.0}


def by_key(recs):
    return {r.key: r for r in recs}


def test_gold_parses_each_karat_per_gram():
    recs = by_key(goldapi.parse_gold(GOLD_PAYLOAD, URL))
    assert recs["gold24"].value == 433.3 and recs["gold24"].unit == "AED/gram"
    assert recs["gold21"].value == 379.1
    assert recs["xau_oz"].unit == "AED/oz"


def test_gold_is_labelled_as_international_spot_not_dubai_retail():
    rec = by_key(goldapi.parse_gold(GOLD_PAYLOAD, URL))["gold24"]
    assert "international spot" in rec.source_name
    assert "not Dubai retail" in rec.extra["basis"]


def test_silver_is_converted_from_ounce_to_gram_and_marked_derived():
    rec = goldapi.parse_silver(SILVER_PAYLOAD, "https://www.goldapi.io/api/XAG/AED")[0]
    assert rec.value == round(162.0 / 31.1035, 2)   # 5.21 AED/gram
    assert rec.extra["derived_from"].startswith("price per oz")


def test_parsed_values_pass_validation_bounds():
    for rec in goldapi.parse_gold(GOLD_PAYLOAD, URL) + goldapi.parse_silver(SILVER_PAYLOAD, URL):
        check_value(rec)  # gram prices fall inside the gold/silver bounds


def test_missing_field_is_rejected_not_guessed():
    broken = dict(GOLD_PAYLOAD); del broken["price_gram_24k"]
    with pytest.raises(ValidationError):
        goldapi.parse_gold(broken, URL)


def test_wrong_type_is_rejected():
    with pytest.raises(ValidationError):
        goldapi.parse_silver({"price": "n/a"}, URL)


def test_missing_key_fails_fast_without_network(monkeypatch):
    monkeypatch.delenv("GOLDAPI_KEY", raising=False)
    with pytest.raises(ValidationError):
        goldapi._get("XAU", key=None)


def test_http_error_message_does_not_leak_key(monkeypatch):
    import urllib.error
    def fake_urlopen(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 429, "quota", {}, None)
    monkeypatch.setattr(goldapi.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(ValidationError) as ei:
        goldapi._get("XAU", key="SECRET-123")
    assert "429" in str(ei.value) and "SECRET-123" not in str(ei.value)
