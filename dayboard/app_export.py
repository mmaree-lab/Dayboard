"""Builds the exact data shape the Dayboard app reads, from the database plus reviewed manual files.

Rules:
  - Fuel, metals and oil come only from validated records in the database.
  - Holidays and events come from data/manual/*.json. Unreviewed entries are shown with a 'pending review' label,
    and listed in status.awaiting_review. Entries with a 'reviewed_by' name are shown without the label.
  - Every published item must have an https source link.
"""
import json
from datetime import date
from pathlib import Path

from .models import ValidationError
from . import store

FUEL_KEYS = {"super98": "s98", "special95": "s95", "eplus91": "e91", "diesel": "dsl"}
HISTORY_DAYS = 60
MANUAL_DIR = Path("data/manual")


def _latest(con, kind, key):
    row = con.execute("SELECT value, as_of, extra, source_name, source_url FROM records "
                      "WHERE kind=? AND key=? AND value IS NOT NULL ORDER BY as_of DESC LIMIT 1",
                      (kind, key)).fetchone()
    if not row:
        return None
    return {"value": row[0], "as_of": row[1], "extra": json.loads(row[2] or "{}"),
            "source": row[3], "source_url": row[4]}


def _history(con, kind, key):
    rows = con.execute("SELECT as_of, value FROM records WHERE kind=? AND key=? AND value IS NOT NULL "
                       "ORDER BY as_of DESC LIMIT ?", (kind, key, HISTORY_DAYS)).fetchall()
    return [{"d": _short(r[0]), "v": round(r[1], 2)} for r in reversed(rows)]


def _short(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def _check_https(item, label):
    if not str(item.get("source_url", "")).startswith("https://"):
        raise ValidationError(f"{label}: source_url must be https")


def build(con, status: dict, manual_dir: Path = MANUAL_DIR) -> dict:
    awaiting = []

    # ---- fuel ----
    fuel = []
    for key, short in FUEL_KEYS.items():
        rec = _latest(con, "fuel", key)
        if rec is None:
            continue
        prev = rec["extra"].get("previous_price")
        if prev is None:
            awaiting.append(f"fuel {key}: previous month price missing")
            continue
        fuel.append({"key": short, "nov": prev, "dec": rec["value"], "as_of": rec["as_of"],
                     "source_url": rec["source_url"]})

    # ---- metals (goldapi, AED) ----
    gold = {}
    for karat in ("24", "22", "21", "18"):
        rec = _latest(con, "gold", f"gold{karat}")
        if rec:
            gold[karat] = rec["value"]
    gold_oz = _latest(con, "gold_oz", "xau_oz")
    silver = _latest(con, "silver", "silver")

    # ---- oil: no live connector yet, so it stays empty and the app shows a placeholder ----
    brent = _history(con, "brent", "brent_settle")

    # ---- holidays & events: manual, human-reviewed ----
    holidays, events = [], []
    for item in _load(manual_dir / "holidays.json"):
        label = f"holiday {item.get('date')}"
        _check_https(item, label)
        if not item.get("reviewed_by"):
            awaiting.append(f"{label}: shown with 'pending review' label")
        holidays.append({k: item[k] for k in ("date", "status", "en", "ar", "hi", "dates")}
                        | {"reviewed": bool(item.get("reviewed_by"))})
    for item in _load(manual_dir / "events.json"):
        label = f"event {item.get('en')}"
        _check_https(item, label)
        if item.get("cat") not in {"shop","music","culture","sport","biz","food","cars"}:
            raise ValidationError(f"{label}: unknown category")
        if not item.get("reviewed_by"):
            awaiting.append(f"{label}: shown with 'pending review' label")
        events.append({k: item[k] for k in ("date","end","cat","emirate","en","ar","hi","loc","src") if k in item}
                      | {"reviewed": bool(item.get("reviewed_by"))})

    return {
        "asOf": status.get("last_run", "")[:10],
        "isSample": False,
        "status": {"ok": status.get("ok", False), "last_run": status.get("last_run"), "awaiting_review": awaiting},
        "fuel": fuel,
        "gold": gold,
        "goldOzAED": round(gold_oz["value"], 2) if gold_oz else None,
        "silverAEDg": round(silver["value"], 2) if silver else None,
        "goldHist": _history(con, "gold", "gold24"),
        "silverHist": _history(con, "silver", "silver"),
        "brentHist": brent,
        "holidays": holidays,
        "events": events,
    }


def _load(path: Path) -> list:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValidationError(f"{path}: expected a JSON list")
    return data
