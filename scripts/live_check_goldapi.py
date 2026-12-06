"""Live check for goldapi.io. Run once with a real key BEFORE enabling the daily schedule.

    GOLDAPI_KEY=xxxxx python scripts/live_check_goldapi.py

What it does:
  1. Calls XAU/AED and XAG/AED exactly as the daily job does.
  2. Prints every field name received, so the field names our parser expects can be confirmed.
  3. Checks the expected fields exist and the values pass the sanity bounds.
  4. Exits 0 only if everything checks out. Never prints the key.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dayboard.sources import goldapi  # noqa: E402
from dayboard.validate import check_value  # noqa: E402
from dayboard.models import ValidationError  # noqa: E402

EXPECTED_GOLD_FIELDS = ["price", "price_gram_24k", "price_gram_22k", "price_gram_21k", "price_gram_18k"]
EXPECTED_SILVER_FIELDS = ["price"]


def main() -> int:
    if not os.environ.get("GOLDAPI_KEY"):
        print("FAIL: GOLDAPI_KEY is not set. Export it and run again.")
        return 2

    problems = []
    try:
        gold_payload = goldapi._get("XAU")
        silver_payload = goldapi._get("XAG")
    except ValidationError as e:
        print(f"FAIL: request failed: {e}")
        return 1

    print("XAU/AED fields received:", sorted(gold_payload.keys()))
    print("XAG/AED fields received:", sorted(silver_payload.keys()))

    for f in EXPECTED_GOLD_FIELDS:
        if f not in gold_payload:
            problems.append(f"gold field missing: {f}")
    for f in EXPECTED_SILVER_FIELDS:
        if f not in silver_payload:
            problems.append(f"silver field missing: {f}")

    if problems:
        print("FAIL:", "; ".join(problems))
        print("Fix the field names in dayboard/sources/goldapi.py to match the list above.")
        return 1

    try:
        records = goldapi.parse_gold(gold_payload, f"{goldapi.BASE}/XAU/AED") \
                + goldapi.parse_silver(silver_payload, f"{goldapi.BASE}/XAG/AED")
        for r in records:
            check_value(r)
    except ValidationError as e:
        print(f"FAIL: parsed values rejected: {e}")
        return 1

    print("\nParsed values (AED):")
    for r in records:
        print(f"  {r.key:<8} {r.value:>12}  {r.unit:<8} as_of={r.as_of}")
    print("\nPASS: fields present, values inside sanity bounds.")
    print("Compare the gram prices with a current Dubai rate: expect a gap, since this is international spot.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
