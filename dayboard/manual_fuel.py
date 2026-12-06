"""Reads the monthly fuel announcement saved in the repo (data/manual/fuel_announcement.txt).
Config lives in data/manual/fuel_source.json: {"url", "effective", "layout", "new_column"}.
If either file is missing, nothing is added. Parsing errors are logged, not raised, so the other sources still publish."""
import json
import logging
from datetime import date
from pathlib import Path

from .sources.fuel import parse_announcement
from .models import ValidationError

log = logging.getLogger("dayboard.manual_fuel")
TEXT = Path("data/manual/fuel_announcement.txt")
CONFIG = Path("data/manual/fuel_source.json")


def load_manual_fuel():
    if not (TEXT.exists() and CONFIG.exists()):
        return []
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    try:
        return parse_announcement(TEXT.read_text(encoding="utf-8"),
                                  date.fromisoformat(cfg["effective"]), cfg["url"],
                                  cfg.get("layout", "prose"), int(cfg.get("new_column", 1)))
    except (ValidationError, KeyError, ValueError) as e:
        log.error("manual fuel not ingested: %s", e)
        return []
