# MAHLIKA Global Media System

A free-first, local Windows starter for collecting global financial-news headlines and preparing editable drafts.

## Quick start
1. Download or clone this repository to your Windows computer.
2. Install Python 3.10 or newer and enable **Add Python to PATH**.
3. Double-click `SETUP_MAHLIKA.bat` once.
4. Double-click `START_MAHLIKA.bat`.
5. Open http://127.0.0.1:8765 and select **Collect now**.

## Included now
- Public GDELT headline discovery across six categories.
- Duplicate URL filtering and local SQLite storage.
- Automatic collection every 30 minutes while the application remains running.
- Basic editable MAHLIKA draft text with source links.
- Local-only web dashboard.

## Free-use and safety notes
- Python standard library only; no pip packages or API keys needed for this starter.
- GDELT availability and usage policies apply. Internet connection required.
- Headlines and links are not full-article republication rights and are not independently fact-checked.
- This starter does not yet provide dependable live prices, AI generation, or social publishing.
- Social auto-publishing remains disabled until official account integrations, permissions, testing and safeguards are configured. Never commit access tokens or passwords to this repository.
- This app binds to 127.0.0.1 and is not a public website. Keep the terminal open while it runs.
- For information and education only; not investment advice.

## Next development milestones
1. Add permitted public market-data sources.
2. Add economic-calendar feeds.
3. Improve source validation and editorial queue.
4. Add official social-platform integrations and approval controls.
5. Add local analytics and optional cloud deployment only if a genuinely free option is available.
