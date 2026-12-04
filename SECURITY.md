# Security notes

- The starter binds only to 127.0.0.1 by default and is intended for a trusted personal computer.
- Do not expose the local web server to the public internet.
- Do not commit secrets, tokens, passwords, or private account data.
- The app stores collected headlines and editorial drafts in a local SQLite database (mahlika.db); that file is ignored by Git.
- Public source URLs are treated as untrusted input. Review links before opening them.
- Keep Python and the operating system updated.
- Back up the local database if editorial drafts matter.
- This application is not a broker, exchange, wallet, trading bot, or financial execution system.

## Local form protections

The dashboard uses a per-page CSRF token in a hidden form field and an HttpOnly, SameSite=Strict cookie, validates the request host and same-origin Origin header when supplied, limits form bodies to 20 KB, and sends no-store and nosniff response headers. These controls reduce browser-based cross-site request risks; they do not replace authentication or make public-network exposure safe. Keep the service bound to 127.0.0.1.
