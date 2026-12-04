# MAHLIKA economic calendar plan

## Scope

The calendar should cover scheduled central-bank decisions, inflation releases, employment data, GDP, retail sales, PMI releases where an official publisher exists, government debt/auction events and major statistical releases.

## Source policy

Prefer official calendars and event pages:
- Federal Reserve: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
- US Bureau of Labor Statistics release schedule: https://www.bls.gov/schedule/news_release/
- US Bureau of Economic Analysis release schedule: https://www.bea.gov/news/schedule
- European Central Bank: https://www.ecb.europa.eu/press/calendars/html/index.en.html
- Bank of England: https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes
- Bank of Japan: https://www.boj.or.jp/en/mopo/mpmsche_minu/index.htm
- Statistics Canada release schedule: https://www.statcan.gc.ca/en/subjects-start
- Australian Bureau of Statistics release calendar: https://www.abs.gov.au/release-calendar

These are official source pages for checking event dates and announcements. They are not all machine-readable feeds. Do not claim a fully automated global calendar until a machine-readable endpoint has been verified for each source.

## Required event fields

- event title and country/region
- publishing institution
- scheduled date and time
- IANA timezone and UTC timestamp
- importance classification with documented criteria
- prior/consensus/actual values only when licensed and sourced
- event status (scheduled, postponed, released, cancelled)
- official source URL and last checked timestamp

## Timezone and update rules

Store times in UTC and retain the original timezone. Display the viewer's timezone explicitly. Do not silently assume Kuwait time or convert without showing the timezone label. Re-check event pages regularly; official schedules can change. Preserve the last checked time and flag stale events.

## Not in scope

No unsupported consensus estimates, invented actual values, or claims that the calendar is exhaustive. No trade alerts or recommendations based on calendar events. The calendar is for awareness and education only.
