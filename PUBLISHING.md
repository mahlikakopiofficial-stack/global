# Social publishing and account connection plan

## Current status
Social publishing is deliberately OFF. The local editorial desk can collect stories, store them, and prepare editable drafts. It does not yet connect to YouTube, Instagram, Facebook, X, TikTok, or Telegram.

## Why it is not switched on yet
Each platform has its own developer registration, OAuth permissions, review rules, content requirements, rate limits, and sometimes paid/API restrictions. The repository does not contain the user's account credentials, and credentials must never be committed to GitHub.

## Required rollout
1. Confirm the exact channels MAHLIKA will use.
2. Create/confirm the brand accounts and enable account security.
3. Register official developer applications where required.
4. Configure OAuth or bot credentials locally using environment variables or a local secrets store.
5. Implement and test one platform adapter at a time in dry-run mode.
6. Test text, links, media, duplicate prevention, rate limits, and error handling.
7. Keep human approval as the default. Any future automatic queue must publish only items explicitly approved by an authorized editor.
8. Enable a platform only after a successful private/test publication and explicit owner confirmation.

## Secret handling
- Never paste access tokens, passwords, recovery codes, or client secrets into source files or GitHub.
- Never commit .env files.
- Revoke and rotate any credential accidentally exposed.
- Keep publishing disabled when a token expires or an API returns an authorization error.

## Current configuration
`auto_publish` is false. Do not change it to true to simulate a connection. A working integration and verified account authorization are required first.
