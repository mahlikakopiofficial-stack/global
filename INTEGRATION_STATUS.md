# Platform integration status

## Instagram
Status: content preparation is implemented; live publishing is NOT connected.

- The supported route is the official Instagram Platform API for a Professional account (Creator or Business), not a personal account.
- Instagram Login currently documents the `instagram_business_basic` and `instagram_business_content_publish` permissions.
- Publishing Reels requires a supported video and a publicly accessible media URL while Meta fetches it.
- Account conversion alone does not provide API credentials or guarantee access. App registration, permissions, platform requirements, and any applicable review or publishing authorization must be completed.
- Teen Account protections and account-age requirements still apply. If a change to account privacy or visibility needs parent/guardian approval, use the platform's official supervision flow. Do not bypass age checks or set an inaccurate birthday.

Official docs: https://developers.facebook.com/documentation/instagram-platform/content-publishing

## YouTube
Status: content preparation is implemented; live upload is NOT connected.

- Intended format: vertical educational Shorts.
- Upload uses YouTube Data API v3 `videos.insert` and OAuth 2.0 with the `youtube.upload` scope.
- First validation should upload privately or unlisted to the intended channel.
- A Google Cloud project, enabled YouTube Data API, OAuth client, authorized channel owner, and policy/quota checks are required.
- If a supervised account or age restriction prevents the required authorization, do not bypass it; have an eligible parent/guardian or account owner review the permitted route.

Official docs: https://developers.google.com/youtube/data/guides/uploading_a_video

## Media hosting
Instagram's publishing API fetches media from a publicly accessible URL. The current MAHLIKA local server binds only to 127.0.0.1 and cannot serve that role. A separate, approved public media host is still needed. Do not expose the local dashboard to the public internet and do not reuse another project’s hosting without explicit approval.

## Global integration rule
No credential is requested in chat. No credential is committed to GitHub. No platform is enabled by changing a boolean alone. Each adapter must implement OAuth/authentication, private dry-run, explicit account authorization, duplicate prevention, bounded retries, rate/quota limits, result logging, and a private test. Follow platform terms and account age/eligibility rules.
