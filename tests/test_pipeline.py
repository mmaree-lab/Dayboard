import json
from datetime import date, timedelta
from dayboard.models import Record
from dayboard import run_daily, store


def gold(value, as_of=date(2026, 12, 4)):
    return Record(kind="gold", key="gold24", value=value, unit="AED/gram", as_of=as_of,
                  source_name="Dubai Jewellery Group", source_url="https://www.khaleejtimes.com/x")


def fuel(key, value):
    return Record(kind="fuel", key=key, value=value, unit="AED/litre", as_of=date(2026, 12, 1),
                  source_name="WAM", source_url="https://www.wam.ae/x")


def test_end_to_end_publishes_valid_and_exports_json(tmp_path):
    db, out = str(tmp_path / "d.db"), str(tmp_path / "out.json")
    status = run_daily.run([gold(442.75), fuel("super98", 3.28)], db=db, out=out)
    data = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert status["published"] == 2 and status["ok"]
    assert data["metals"][0]["value"] == 442.75
    assert data["fuel"][0]["value"] == 3.28
    assert data["fuel"][0]["source_url"].startswith("https://")


def test_bad_value_is_rejected_and_last_good_value_is_kept(tmp_path):
    db, out = str(tmp_path / "d.db"), str(tmp_path / "out.json")
    run_daily.run([gold(442.75, as_of=date(2026, 12, 3))], db=db, out=out)
    status = run_daily.run([gold(4427.5, as_of=date(2026, 12, 4))], db=db, out=out)  # decimal error
    data = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert status["rejected"] and not status["ok"]
    assert data["metals"][0]["value"] == 442.75      # still the last good value


def test_large_move_goes_to_pending_review(tmp_path):
    db, out = str(tmp_path / "d.db"), str(tmp_path / "out.json")
    run_daily.run([gold(440.0, as_of=date(2026, 12, 3))], db=db, out=out)
    status = run_daily.run([gold(300.0, as_of=date(2026, 12, 4))], db=db, out=out)
    assert status["held"] == ["gold24"]
    con = store.connect(db)
    assert con.execute("SELECT COUNT(*) FROM pending").fetchone()[0] == 1
    data = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert data["metals"][0]["value"] == 440.0       # held value does not reach the app


def test_failed_source_does_not_block_others(monkeypatch, tmp_path):
    from dayboard import fetch_all
    def boom(): raise RuntimeError("source down")
    monkeypatch.setattr(fetch_all, "_fuel", boom)
    monkeypatch.setattr(fetch_all, "_metals", lambda: [gold(442.75)])
    monkeypatch.setattr(fetch_all, "_oil", lambda: [])
    recs = fetch_all.fetch_all()
    assert len(recs) == 1
