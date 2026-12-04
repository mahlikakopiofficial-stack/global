# MAHLIKA system architecture and completion boundaries

## Product goal

A free-first, local-first global financial media workspace for source discovery, market context, editorial production, human review and later authorised distribution.

Brand: MAHLIKA (pronounced “Malika”)  
Tagline: Understand the World. Follow the Markets.  
Identity: premium black, gold and white.

## Planned layers

1. Collection — public RSS/API sources and GDELT discovery; bounded requests, source attribution, URL deduplication and collection logs.
2. Reference data — market quotes and macroeconomic calendar entries only from documented public endpoints with timestamps, provider labels and delay/coverage notes.
3. Editorial — draft templates for breaking news, explainers, daily/weekly briefings, market wrap-ups and video scripts.
4. Review — source verification, fact/analysis separation, copyright checks, correction trail and explicit human approval.
5. Distribution — separate platform adapters; dry-run first; credentials stored locally; no secrets in Git; per-platform enable switches.
6. Operations — local scheduler, backups, logs, health checks, duplicate prevention and recovery instructions.

## Current verified implementation scope

The current branch contains a Python standard-library local dashboard, GDELT headline discovery, three configured official central-bank RSS feeds, SQLite storage, editorial drafts/statuses, basic automated tests and GitHub Actions.

It is not yet a complete production newsroom. No real-time quote service, comprehensive global economic calendar, AI writing, social OAuth, upload adapter, public hosting, analytics or end-to-end Windows test is claimed complete.

## Design rules

- Localhost only by default; never expose the unauthenticated dashboard to a public network.
- No trading, brokerage, wallet, order-entry or investment execution capability.
- No individualized investment recommendations or guaranteed outcomes.
- Every quote record must carry provider, symbol, currency, timestamp and delay/coverage status.
- Never mix delayed daily data with live intraday data without a clear label.
- Store dates in UTC; render local time with an explicit timezone label.
- Every published item must have a source trail, editor approval and platform result ID.
- Retries must be bounded and idempotent; never blindly repeat a post after an ambiguous timeout.
- Disable publishing when credentials are invalid, permissions are missing or duplicate status is uncertain.

## External dependencies that cannot be completed by repository code alone

- A user's official platform accounts and eligibility conditions.
- Platform developer application approval and OAuth consent.
- Channel/page identifiers and account permissions.
- Any API quota or paid tier required by a provider.
- Windows runtime testing on the user's own computer.
- Final editorial and legal review before public launch.

## Release gates

A release is not ready merely because GitHub Actions passes. Required gates: unit tests, provider-fixture integration tests, manual provider smoke tests, Windows setup/start test, persistence/recovery test, basic security review and supervised dry-run for each publishing adapter.
