# MAHLIKA Global Media System

**Brand:** MAHLIKA (pronounced “Malika”)  
**Tagline:** Understand the World. Follow the Markets.  
**Visual identity:** premium black, gold and white  
**Purpose:** global financial news and financial literacy

## Project status

This repository is the working source for the free-first MAHLIKA local editorial desk. The current build is a local news discovery and editorial workflow, not yet a fully connected social-media publishing service.

### Included in this build
- Python standard-library application; no pip packages or paid API key required.
- Local dashboard at http://127.0.0.1:8765.
- GDELT headline discovery across global finance, crypto, forex, stocks, commodities and central-bank topics.
- Public RSS discovery feeds for selected central-bank sources.
- URL deduplication and local SQLite storage.
- Automatic collection every 30 minutes while the app is running.
- Editable editorial drafts with source attribution and an educational disclaimer.
- Editorial workflow: draft, review, approved, rejected.
- Local-only default binding and Git-ignored database.
- Editorial, security and publishing setup documentation.
- Unit tests for core URL, duplicate and draft behavior.

### Not yet connected / not to be represented as complete
- YouTube, Instagram, Facebook, X, TikTok or Telegram publishing.
- Social account OAuth, app review, tokens or channel permissions.
- Automated AI writing or fact verification.
- Live stock, forex, crypto or commodity prices.
- A hosted public website or cloud scheduler.
- Performance analytics from social accounts.

Publishing is intentionally disabled. A social integration needs the user's account setup, platform-specific authorization, testing and explicit approval. Do not commit credentials to GitHub.

## Run on Windows

1. Install Python 3.10 or newer and enable **Add Python to PATH**.
2. Download the repository ZIP or clone it to a folder.
3. Double-click `SETUP_MAHLIKA.bat`.
4. Double-click `START_MAHLIKA.bat`.
5. Open http://127.0.0.1:8765 in the same computer's browser.
6. Select **Collect latest news now** or let the scheduled collector run.

The computer must remain on and the application must remain open for local scheduled collection. Closing the terminal stops it.

## Run tests

From the repository folder:

```sh
python -m unittest discover -s tests -v
```

## Files
- `app.py` — local dashboard, GDELT/RSS collectors, SQLite database and editorial queue.
- `config.json` — collection schedule and public source configuration.
- `tests/` — automated core tests.
- `EDITORIAL_STANDARDS.md` — editorial and financial-content rules.
- `SOURCES.md` — official feed register and source verification rules.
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
