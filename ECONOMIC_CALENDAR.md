# MAHLIKA economic calendar

## Active integration

The local dashboard now polls the official US Bureau of Labor Statistics (BLS) iCalendar feed:

- iCalendar: https://www.bls.gov/schedule/news_release/bls.ics
- Schedule page: https://www.bls.gov/schedule/
- Policy and event-time notes: https://www.bls.gov/about-bls/dissemination.htm

BLS states that its calendar includes most upcoming national-office releases, is updated as needed, and that the calendar times are Eastern Time. The application stores event timestamps in UTC and retains the source timezone for display. BLS's seven Principal Federal Economic Indicators (PFEI) are marked separately from other releases. This is a US calendar only.

## Required event fields

- Event title and country/region
- Publishing institution
- Scheduled date and time
- Original timezone and UTC timestamp
- Classification (PFEI or other BLS release)
- Event status when present (confirmed, tentative, cancelled)
- Official source page and last checked timestamp

## Other official calendars documented for future adapters

- Federal Reserve FOMC: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
- European Central Bank: https://www.ecb.europa.eu/press/calendars/html/index.en.html
- Bank of England: https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes
- Bank of Japan: https://www.boj.or.jp/en/mopo/mpmsche_minu/index.htm
- US Bureau of Economic Analysis: https://www.bea.gov/news/schedule
- Statistics Canada: https://www.statcan.gc.ca/en/subjects-start
- Australian Bureau of Statistics: https://www.abs.gov.au/release-calendar

These additional pages are not wired into the collector yet. Do not claim the calendar is comprehensive or global.

## Timezone and update rules

Store event times in UTC and retain the publisher's timezone. Display the timezone label. Re-check the official feed regularly; schedules can change. Preserve the last checked time and expose cancelled/tentative status when supplied. Do not infer missing event times.

## Not in scope

No unsupported consensus estimates, invented actual values, or trade alerts/recommendations. The calendar is for awareness and education only.
