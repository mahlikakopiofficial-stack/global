# MAHLIKA operations guide

## Normal local operation

1. Use a supported Windows computer with Python 3.10+ installed.
2. Download or clone only this repository.
3. Run SETUP_MAHLIKA.bat, then START_MAHLIKA.bat.
4. Open http://127.0.0.1:8765 on the same computer.
5. Review source discoveries; open original publisher links.
6. Draft, verify, edit, and move copy through draft → review → approved/rejected.
7. “Approved” is an internal editorial state only. It does not publish anything.

The computer and app must remain running for local scheduled collection. Sleep or closing the app pauses collection.

## Data and backups

- The local SQLite database is mahlika.db in the application folder and is excluded from Git.
- Stop the app before copying the database for a consistent backup.
- Keep a dated backup in a separate trusted location.
- Do not upload a database containing private editorial notes or account information.
- Restore by closing the app, preserving the current database as a backup, copying the selected backup as mahlika.db, then restarting.
- Test restore with a copy before relying on a backup.

## Troubleshooting

- Port in use: close the other local app using port 8765 or change the configured port.
- Python not found: install Python 3.10+ and enable PATH, then reopen the terminal.
- No stories: press Collect latest news now; inspect source errors/log output; providers may be temporarily unavailable.
- Duplicate stories: URL deduplication is expected; syndicated stories with different URLs may still appear more than once.
- RSS source health: open the dashboard's RSS source health panel after a collection run. OK means the latest poll succeeded; ERROR shows the latest failed poll while preserving the last successful timestamp; STALE means a formerly healthy feed has not been checked for three collection intervals (minimum one hour). Some official publishers may rate-limit or temporarily block automated requests; use the publisher link and do not infer feed health from the configured URL alone.
- Browser cannot connect: confirm the terminal says MAHLIKA is running and use the same computer.
- Never solve a connection issue by binding to 0.0.0.0 or exposing the port publicly.

## Security and account safety

- Never paste passwords, API keys, OAuth tokens, recovery codes or bot tokens into chat, issues, commits or source files.
- Do not share the local dashboard on a public network.
- Keep publishing disabled until an official integration is tested in dry-run and private test.
- Follow platform account security, eligibility and age rules; do not bypass them.
