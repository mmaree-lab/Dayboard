import pytest
from datetime import date
from dayboard.models import ValidationError
from dayboard.sources.fred import parse_fred_csv

NEW_HEADER = "observation_date,DCOILBRENTEU\n2026-11-30,94.79\n2026-12-01,94.79\n2026-12-02,.\n2026-12-03,92.94\n"
OLD_HEADER = "DATE,VALUE\n2026-12-01,94.79\n2026-12-03,92.94\n"


def test_parses_new_header_and_skips_placeholders():
    recs = parse_fred_csv(NEW_HEADER)
    assert [(r.as_of.isoformat(), r.value) for r in recs] == [
        ("2026-11-30", 94.79), ("2026-12-01", 94.79), ("2026-12-03", 92.94)]
    assert all(r.unit == "USD/bbl" and r.key == "brent_settle" for r in recs)


def test_parses_old_header():
    assert len(parse_fred_csv(OLD_HEADER)) == 2


def test_since_filter():
    recs = parse_fred_csv(NEW_HEADER, since=date(2026, 12, 1))
    assert [r.as_of.isoformat() for r in recs] == ["2026-12-01", "2026-12-03"]


def test_unexpected_header_rejected():
    with pytest.raises(ValidationError):
        parse_fred_csv("<html>error</html>")


def test_empty_series_rejected():
    with pytest.raises(ValidationError):
        parse_fred_csv("DATE,VALUE\n2026-12-02,.\n")
