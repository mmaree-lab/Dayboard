import json
import pytest
from datetime import date
from pathlib import Path
from dayboard import store, app_export
from dayboard.models import Record, ValidationError


def seed(tmp_path):
    con = store.connect(str(tmp_path / "d.db"))
    store.upsert(con, Record(kind="fuel", key="super98", value=3.28, unit="AED/litre", as_of=date(2026,12,1),
                             source_name="WAM", source_url="https://www.wam.ae/x", extra={"previous_price": 4.16}))
    store.upsert(con, Record(kind="gold", key="gold24", value=433.3, unit="AED/gram", as_of=date(2026,12,4),
                             source_name="goldapi", source_url="https://www.goldapi.io/api/XAU/AED"))
    return con


def manual(tmp_path, holidays=None, events=None):
    d = tmp_path / "manual"; d.mkdir()
    (d / "holidays.json").write_text(json.dumps(holidays or []), encoding="utf-8")
    (d / "events.json").write_text(json.dumps(events or []), encoding="utf-8")
    return d


HOL = {"date":"2027-01-01","status":"ok","en":"x","ar":"x","hi":"x","dates":{"en":"x","ar":"x","hi":"x"},
       "source_url":"https://u.ae/x","reviewed_by":""}


def test_unreviewed_holidays_are_shown_with_pending_flag(tmp_path):
    out = app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path, holidays=[HOL]))
    assert out["holidays"][0]["reviewed"] is False
    assert any("pending review" in x for x in out["status"]["awaiting_review"])


def test_reviewed_holiday_is_published(tmp_path):
    reviewed = dict(HOL, reviewed_by="Ahmed, 2026-12-06")
    out = app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path, holidays=[reviewed]))
    assert out["holidays"][0]["date"] == "2027-01-01" and out["holidays"][0]["reviewed"] is True


def test_http_source_is_rejected_even_if_reviewed(tmp_path):
    bad = dict(HOL, reviewed_by="Ahmed", source_url="http://u.ae/x")
    with pytest.raises(ValidationError):
        app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path, holidays=[bad]))


def test_fuel_uses_previous_price_for_change(tmp_path):
    out = app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path))
    assert out["fuel"][0] == {"key": "s98", "nov": 4.16, "dec": 3.28, "as_of": "2026-12-01",
                              "source_url": "https://www.wam.ae/x"}


def test_missing_oil_is_empty_not_invented(tmp_path):
    out = app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path))
    assert out["brentHist"] == []


def test_unknown_event_category_is_rejected(tmp_path):
    ev = {"date":"2027-01-01","cat":"politics","emirate":"dubai","en":"x","ar":"x","hi":"x","loc":{"en":"x","ar":"x","hi":"x"},"src":"x","source_url":"https://x","reviewed_by":"a"}
    with pytest.raises(ValidationError):
        app_export.build(seed(tmp_path), {}, manual_dir=manual(tmp_path, events=[ev]))
