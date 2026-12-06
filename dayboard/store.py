"""SQLite store with last-known-good values, plus JSON export consumed by the app."""
import json
import sqlite3
from datetime import date
from pathlib import Path
from .models import Record


def connect(path: str = "data/dayboard.db") -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE IF NOT EXISTS records (
        kind TEXT, key TEXT, as_of TEXT, value REAL, unit TEXT,
        source_name TEXT, source_url TEXT, fetched_at TEXT, extra TEXT,
        PRIMARY KEY (kind, key, as_of))""")
    con.execute("""CREATE TABLE IF NOT EXISTS pending (
        kind TEXT, key TEXT, as_of TEXT, value REAL, reason TEXT, created_at TEXT,
        PRIMARY KEY (kind, key, as_of))""")
    return con


def last_value(con, kind: str, key: str) -> float | None:
    row = con.execute("SELECT value FROM records WHERE kind=? AND key=? AND value IS NOT NULL "
                      "ORDER BY as_of DESC LIMIT 1", (kind, key)).fetchone()
    return row[0] if row else None


def last_date(con, kind: str, key: str):
    row = con.execute("SELECT MAX(as_of) FROM records WHERE kind=? AND key=? AND value IS NOT NULL",
                      (kind, key)).fetchone()
    return date.fromisoformat(row[0]) if row and row[0] else None


def upsert(con, rec: Record) -> None:
    con.execute("INSERT OR REPLACE INTO records VALUES (?,?,?,?,?,?,?,?,?)",
                (rec.kind, rec.key, rec.as_of.isoformat(), rec.value, rec.unit,
                 rec.source_name, rec.source_url, rec.fetched_at, json.dumps(rec.extra, ensure_ascii=False)))
    con.commit()


def hold_for_review(con, rec: Record, reason: str) -> None:
    con.execute("INSERT OR REPLACE INTO pending VALUES (?,?,?,?,?,datetime('now'))",
                (rec.kind, rec.key, rec.as_of.isoformat(), rec.value, reason))
    con.commit()


def export_json(con, out_path: str, generated_at: str, status: dict) -> None:
    """Write the file the app reads. Only published (non-pending) records appear."""
    def rows(kind):
        cur = con.execute("""SELECT key, as_of, value, unit, source_name, source_url, fetched_at, extra
                             FROM records WHERE kind=? AND as_of = (
                               SELECT MAX(as_of) FROM records r2 WHERE r2.kind=records.kind AND r2.key=records.key)
                             ORDER BY key""", (kind,))
        return [dict(zip(["key","as_of","value","unit","source","source_url","fetched_at","extra"], r)) for r in cur]
    payload = {"generated_at": generated_at, "status": status,
               "fuel": rows("fuel"), "metals": rows("gold") + rows("gold_oz") + rows("silver"), "oil": rows("brent"),
               "holidays": rows("holiday"), "events": rows("event")}
    for k in ("extra",):
        for section in payload.values():
            if isinstance(section, list):
                for item in section:
                    if isinstance(item.get("extra"), str):
                        item["extra"] = json.loads(item["extra"])
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
