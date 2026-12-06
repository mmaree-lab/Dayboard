# Dayboard backend

## Daily (automatic, via GitHub Actions at 06:00 Gulf time)
1. Tests run (`pytest`).
2. `dayboard.run_daily` pulls gold and silver from goldapi.io (needs secret `GOLDAPI_KEY`), validates, and stores.
3. `dayboard.build_app` writes `data/dayboard-app.html` with the data embedded.
4. `scripts/smoke_render.js` renders every screen in ar/en/hi and fails on empty values.

## Monthly (manual, fuel)
    python -m dayboard.ingest_fuel announcement.txt <official-url> --effective 2027-01-01 --layout table

Fuel is saved by a person from the official announcement, then ingested. Parsing refuses ambiguous text.

## Manual review (holidays and events)
Entries in `data/manual/*.json` are published only when `reviewed_by` is filled in.
Unreviewed entries are listed under `status.awaiting_review`.

## Not yet connected
- Brent oil (EIA connector): no live source yet, so the app shows a placeholder.
- Events feed: entries are curated by hand for now.

## Checks
    python run_tests.py          # offline runner (or: python -m pytest)
    python scripts/live_check_goldapi.py   # needs GOLDAPI_KEY, run once before enabling the schedule

## Installable web app (PWA)
1. Push this repo to GitHub, then enable Pages: Settings → Pages → Source: "GitHub Actions".
2. The daily workflow builds `data/site/` and deploys it to `https://<user>.github.io/<repo>/`.
3. iPhone: open the link in Safari → Share → Add to Home Screen.
4. Android: open the link in Chrome → menu → Install app.

Note: the installable version must live on its own HTTPS address. It cannot run inside the claude.ai preview.
