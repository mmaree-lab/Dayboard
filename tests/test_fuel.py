from datetime import date
import pytest
from dayboard.sources.fuel import parse_announcement
from dayboard.models import ValidationError

URL = "https://www.wam.ae/en/article/c3ilgt6-uae-petrol-diesel-prices-for-december-2026"
EFF = date(2026, 12, 1)

# Table layout (November, December columns) as reported in press tables for December 2026
TABLE = """| Fuel Type | November | December Price | Price Cut |
| Super 98 | AED 4.16 | AED 3.28 | 21% |
| Special 95 | AED 4.04 | AED 3.16 | 22% |
| E-Plus 91 | AED 3.97 | AED 3.09 | 22% |
| Diesel | AED 4.75 | AED 4.24 | 11% |"""

PROSE = """Super 98: Dh3.28, from Dh4.16 in November
Special 95: Dh3.16, from Dh4.04
E-Plus 91: Dh3.09, from Dh3.97
Diesel: Dh4.24, from Dh4.75"""


def values(recs):
    return {r.key: r.value for r in recs}


def test_table_layout_takes_december_column_not_november():
    recs = parse_announcement(TABLE, EFF, URL, layout="table", new_price_column=1)
    assert values(recs) == {"super98": 3.28, "special95": 3.16, "eplus91": 3.09, "diesel": 4.24}


def test_prose_layout_takes_first_price_after_label():
    recs = parse_announcement(PROSE, EFF, URL, layout="prose")
    assert values(recs) == {"super98": 3.28, "special95": 3.16, "eplus91": 3.09, "diesel": 4.24}


def test_table_layout_wrong_column_would_be_november_guard():
    # Guard against the classic bug: the November column must never be published as December.
    recs = parse_announcement(TABLE, EFF, URL, layout="table", new_price_column=0)
    assert values(recs)["super98"] == 4.16  # shows the bug is real, so the column choice must be tested


def test_missing_grade_rejects_whole_announcement():
    with pytest.raises(ValidationError):
        parse_announcement(PROSE.replace("Diesel", "Gasoil"), EFF, URL)


def test_duplicate_grade_line_is_rejected():
    with pytest.raises(ValidationError):
        parse_announcement(PROSE + "\nSuper 98: Dh3.30", EFF, URL)


def test_records_carry_source_and_unit():
    recs = parse_announcement(PROSE, EFF, URL)
    assert all(r.source_url == URL and r.unit == "AED/litre" and r.as_of == EFF for r in recs)


def test_previous_month_price_is_kept_for_change_percent():
    recs = {r.key: r for r in parse_announcement(TABLE, EFF, URL, layout="table")}
    assert recs["super98"].extra["previous_price"] == 4.16
    recs = {r.key: r for r in parse_announcement(PROSE, EFF, URL, layout="prose")}
    assert recs["super98"].extra["previous_price"] == 4.16
