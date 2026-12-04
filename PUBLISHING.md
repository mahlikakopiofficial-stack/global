# MAHLIKA Crypto & Forex publishing workflow

## Product scope
MAHLIKA is being focused on two recurring formats:
- Crypto spot-price snapshots with a 24-hour change, clear exchange attribution and an observation timestamp.
- Forex reference-rate snapshots with the provider's observation date. These are central-bank/reference values, not live broker or dealer quotes.
- Major economic and policy headlines from a conservative allowlist of official publishers. These enter the queue as candidates and require editorial review; a headline alone is not treated as a verified full-text story.

The current content-preparation pipeline writes attributed packages and short-video scripts to a local SQLite publishing queue for Instagram and YouTube. It does not yet render or publish media automatically.

## Current safety defaults
- `publisher.enabled=false`
- `publisher.dry_run=true`
- `auto_publish_market_briefs=false`
- `auto_publish_major_news=false`
- Major-news candidates use `needs_editor_review`.
- Market briefs use `awaiting_media_and_account_setup`.
- No access token, refresh token, password, or client secret is included in the repository.
- No trading orders, buy/sell calls, price targets, or personalized financial recommendations are generated.

## Instagram
The supported route is the official Instagram Platform content-publishing API for a Professional account (Creator or Business), not a personal/consumer account. Meta currently documents Instagram Login permissions such as `instagram_business_basic` and `instagram_business_content_publish`. Reels publishing requires a supported video and a publicly accessible media URL at publication time. An app and account owner must complete Meta's current login, permissions, review, and any Page Publishing Authorization requirements that apply.

Official documentation:
- https://developers.facebook.com/documentation/instagram-platform/content-publishing
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login

Account conversion does not guarantee API access. Account age, Teen Account protections, public visibility, regional availability and Meta app review may affect eligibility. Follow Meta's actual account rules and parent/guardian approval requirements; never enter a false birthday or bypass a restriction.

## YouTube
The intended format is a vertical Short uploaded through YouTube Data API v3 using OAuth 2.0 and the `youtube.upload` scope. Use an authorized channel owner, keep the first test upload private or unlisted, and verify the selected channel before enabling scheduling.

Official documentation:
- https://developers.google.com/youtube/data/guides/uploading_a_video
- https://developers.google.com/youtube/data/reference/rest/v3/videos/insert

Google API project setup, OAuth consent, quota and policy requirements must be completed by the eligible account owner. Do not share OAuth secrets in chat or GitHub.

## Market-data sources
- Crypto: Binance Spot public market-data endpoint for BTC/USDT, ETH/USDT, SOL/USDT and XRP/USDT. These are exchange-specific 24-hour ticker values, not a global composite or a trading signal.
- Forex: Frankfurter v2 reference rates. These update according to underlying central-bank/provider schedules and are not live intraday quotes.
- News: official publisher feeds and domains. An official-source headline candidate is still a headline alert; an editor must read the original release before approving it.

Sources:
- https://developers.binance.com/en/docs/products/spot/rest-api
- https://developers.binance.me/en/docs/products/spot/faqs/market_data_only
- https://frankfurter.dev/
- https://frankfurter.dev/methodology/

## What remains before automatic publishing can be enabled
1. Complete data-quality checks on actual local collection, including timestamp freshness and provider outage handling.
2. Add a local video renderer and test its 9:16 MP4 output.
3. Choose an authorized public media host for Instagram assets. A local `127.0.0.1` URL cannot be fetched by Meta.
4. Complete official Meta and Google developer-app setup and OAuth authorization on the account owner's device.
5. Add platform adapters, upload tests, retry/backoff, duplicate protection, quota limits and delivery logs.
6. Test privately/unlisted before any public posting. Keep major-news posts in review until the editorial process is proven.

Until all requirements are met, this queue is preparation-only. Do not turn on a boolean or manually insert tokens to simulate an active connection.
