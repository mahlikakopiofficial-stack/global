# MAHLIKA Global Media System

**Brand:** MAHLIKA (pronounced “Malika”)  
**Tagline:** Understand the World. Follow the Markets.  
**Visual identity:** premium black, gold and white  
**Purpose:** global financial news and financial literacy

## Project status

This repository is the working source for the free-first MAHLIKA local editorial desk. The current build is a local Crypto & Forex content-preparation system with a disabled social-publishing queue. Instagram and YouTube connections are not yet live.

### Included in this build
- Python standard-library application; no pip packages or paid API key required.
- Local dashboard at http://127.0.0.1:8765.
- GDELT headline discovery across global finance, crypto, forex, stocks, commodities and central-bank topics.
- Fourteen configured official RSS/Atom feeds covering central banks across the US, Europe, UK, Japan, Australia and Canada; SEC regulation; Eurostat; US statistical releases; US energy releases; and BIS publications.
- Per-feed source-health monitoring: last check, last successful poll, item count and latest issue.
- URL deduplication and local SQLite storage.
- Public Binance Spot 24-hour snapshots for BTC/USDT, ETH/USDT, SOL/USDT and XRP/USDT (exchange-specific, public market data only).
- A scheduled Crypto & Forex content queue for Instagram and YouTube: market brief packages are prepared twice daily by default; major official-source economic/news headlines are queued for editor review.
- A safe publishing queue with duplicate prevention; platform posting remains disabled until account authorization, video rendering, and public media hosting are ready.
- Automatic news collection every 30 minutes while the app is running; the first collection starts when MAHLIKA launches.
- Dashboard auto-refreshes every 60 seconds in the browser.
- Minimal market brief with topic activity bars and daily reference-history line charts that build as dated provider snapshots arrive.
- Dated USD-base FX reference rates from Frankfurter v2 (not live broker quotes).
- A separate Frankfurter reference panel for gold, silver and selected digital assets, with date, unit and provider coverage labels (not live exchange quotes).
- Selected US CPI and unemployment observations from the public BLS API.
- Upcoming US BLS economic release events from its official iCalendar feed.
- Editable editorial drafts with source attribution and an educational disclaimer.
- Editorial workflow: draft, review, approved, rejected.
- Local-only default binding and Git-ignored database.
- Editorial, security and publishing setup documentation.
- Automated parser, database, request-security and integration tests across Python 3.10–3.13.

### Not yet connected / not to be represented as complete
- Live Instagram or YouTube publishing; the current queue prepares text/captions and video scripts only.
- Social account OAuth, app review, tokens or channel permissions.
- Automated AI writing or fact verification.
- Live forex dealer quotes; Frankfurter values are dated references, while Binance values are Binance Spot 24-hour snapshots.
- A comprehensive global economic calendar (the current calendar integration is US BLS only).
- A hosted public website or cloud scheduler.
- Performance analytics from social accounts.

Publishing is intentionally disabled. A social integration needs the user's account setup, platform-specific authorization, testing and explicit approval. Do not commit credentials to GitHub.

## Run on Windows

1. Install Python 3.10 or newer and enable **Add Python to PATH**.
2. Download the repository ZIP or clone it to a folder.
3. Double-click `SETUP_MAHLIKA.bat`.
4. Double-click `START_MAHLIKA.bat`.
5. Open http://127.0.0.1:8765 in the same computer's browser.
6. Keep the MAHLIKA command window open. The first news collection starts automatically on launch; further collections run every 30 minutes.
7. The dashboard refreshes itself every 60 seconds. Public reference data also refreshes automatically on its configured cadence (12 hours for FX/assets/calendar and no more than once per day for BLS data). Manual refresh controls are optional.

The computer must remain on and the application must remain open for local scheduled collection. Closing the terminal stops it.

## Run tests

From the repository folder:

```sh
python -m unittest discover -s tests -v
```

## Files
- `app.py` — local dashboard, GDELT/RSS collectors, SQLite database, daily reference-history snapshots, SVG charts and editorial queue.
- `market_data.py` — Binance Spot crypto snapshots, Frankfurter FX references and selected BLS historical indicators.
- `publisher.py` — major-official-news candidate rules and attributed Crypto/Forex publishing package preparation.
- `economic_calendar.py` — official BLS iCalendar parser and feed adapter.
- `config.json` — collection schedule and public source configuration.
- `tests/` — automated core tests.
- `EDITORIAL_STANDARDS.md` — editorial and financial-content rules.
- `SOURCES.md` — official feed register and source verification rules.
- RSS source health is stored locally and displayed after each collection run.
- `DATA_PROVIDER_PLAN.md` — market-data providers, free-tier constraints and data-quality rules.
- `ECONOMIC_CALENDAR.md` — official macro calendar sources, timezone and event requirements.
- `CONTENT_TEMPLATES.md` — reusable newsroom and YouTube content structures.
- `SYSTEM_ARCHITECTURE.md` — system layers, constraints and release boundaries.
- `INTEGRATION_STATUS.md` — platform-specific connection prerequisites.
- `OPERATIONS.md` — local run, backup, restore and troubleshooting.
- `RELEASE_CHECKLIST.md` — pre-release quality gates.
- `PUBLISHING.md` — official social integration rollout and credential requirements.
- `SECURITY.md` — local security and secret-handling notes.
- `.env.example` — placeholders only; never add real credentials.

## Editorial and financial-content policy

Headlines are discovery leads, not verified facts. Read and attribute the original report, check important claims, and obtain human editorial approval. Do not republish full articles or media without permission. MAHLIKA content is for information and education only; not investment advice. This system does not execute trades or provide personalized investment recommendations.

## Free-first principle

The current local build uses Python's standard library and public discovery endpoints. Public endpoints can change, impose limits, or become unavailable. No paid service is silently enabled. Review each provider's terms before production use.
