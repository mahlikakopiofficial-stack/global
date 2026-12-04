# Integration status and prerequisites

## YouTube

Status: planned, not connected. Before enabling an adapter, the eligible channel owner must set up a Google Cloud project, enable YouTube Data API, configure OAuth consent/client, authorise the intended channel and complete a supervised test upload. API quota and policy can change. Never put OAuth client secrets or refresh tokens in GitHub. Official docs: https://developers.google.com/youtube/v3/guides/uploading_a_video and https://developers.google.com/identity/protocols/oauth2

## Telegram

Status: not connected. Requires an eligible account owner to create/manage a bot and grant posting permission in the intended channel. Store the bot token locally, never in GitHub or chat. Official docs: https://core.telegram.org/bots/api

## Instagram / Facebook

Status: not connected. Publishing depends on account type, linked assets, app setup, permissions and review. Official docs: https://developers.facebook.com/docs/instagram-platform/ and https://developers.facebook.com/docs/graph-api/

## X

Status: not connected. API access, pricing, permissions and quotas are subject to X developer policies; do not assume automated posting is available on a free tier. Official docs: https://developer.x.com/en/docs

## TikTok

Status: not connected. Posting requires app registration, review and relevant Content Posting API permissions. Official docs: https://developers.tiktok.com/products/content-posting-api/

## Global integration rule

No credential is requested in chat. No credential is committed to GitHub. No platform is enabled by changing a boolean alone. Each adapter must implement authentication, dry-run, explicit human approval, duplicate prevention, bounded retries, result logging and a private test. Follow platform terms and account age/eligibility rules.
