from datetime import date, timedelta
import pytest
from dayboard.models import Record, ValidationError
from dayboard.validate import check_value, check_move
from dayboard.sources.metals import silver_aed_per_gram, spot_records
from dayboard.sources.oil import brent_record
from dayboard.sources.events import event_record

URL = "https://example.gov/x"
TODAY = date.today()


def rec(kind="gold", key="k", value=100.0, as_of=TODAY, url=URL, unit="x"):
    return Record(kind=kind, key=key, value=value, unit=unit, as_of=as_of, source_name="s", source_url=url)


def test_bounds_reject_parse_errors():
    with pytest.raises(ValidationError):
        check_value(rec(kind="fuel", value=318.0))   # decimal point lost
    with pytest.raises(ValidationError):
        check_value(rec(kind="gold", value=None))


def test_future_date_and_http_rejected():
    with pytest.raises(ValidationError):
        check_value(rec(kind="brent", value=90, as_of=TODAY + timedelta(days=3)))
    with pytest.raises(ValidationError):
        check_value(rec(kind="brent", value=90, url="http://insecure.example"))


def test_valid_value_passes():
    check_value(rec(kind="brent", value=92.94))


def test_large_move_is_held_for_review_not_published():
    assert check_move(rec(kind="gold", value=400), previous=442.75) is True   # about -9.6%
    assert check_move(rec(kind="gold", value=440), previous=442.75) is False  # small move


def test_first_value_is_never_held():
    assert check_move(rec(kind="gold", value=440), previous=None) is False


def test_silver_conversion_matches_formula():
    # 44.16 USD/oz / 31.1035 * 3.6725 = 5.2148 AED/g
    assert round(silver_aed_per_gram(44.16), 2) == 5.21


def test_spot_records_label_silver_as_estimate():
    recs = spot_records(3670.0, 44.16, TODAY, "https://feed.example/x")
    silver = [r for r in recs if r.kind == "silver"][0]
    assert silver.extra["aed_per_gram_estimate"] == 5.21


def test_brent_record_unit_and_source():
    r = brent_record(92.94, TODAY, "https://www.eia.gov/opendata/")
    assert r.unit == "USD/bbl" and "EIA" in r.source_name


def test_event_requires_https_and_valid_range():
    with pytest.raises(ValidationError):
        event_record("e", TODAY, None, "dubai", "shop", "http://x")
    with pytest.raises(ValidationError):
        event_record("e", TODAY, TODAY - timedelta(days=1), "dubai", "shop", "https://x")
