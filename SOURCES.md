# MAHLIKA source register

This register separates confirmed official feeds from discovery-only sources. A public feed does not grant permission to republish full articles or media.

## Active feed endpoints configured

| Publisher | Feed URL | Official feed directory | Coverage |
|---|---|---|---|
| Federal Reserve Board | https://www.federalreserve.gov/feeds/press_all.xml | https://www.federalreserve.gov/feeds/feeds.htm | US central-bank press releases |
| European Central Bank | https://www.ecb.europa.eu/rss/press.html | https://www.ecb.europa.eu/home/html/rss.en.html | ECB releases, speeches and interviews |
| Bank of England | https://www.bankofengland.co.uk/rss/news | https://www.bankofengland.co.uk/news | UK central-bank news |
| US Bureau of Labor Statistics — Latest releases | https://www.bls.gov/feed/bls_latest.rss | https://www.bls.gov/help/hlp_rss.htm | US statistical releases and updates |
| US Bureau of Labor Statistics — CPI | https://blsmon1.bls.gov/feed/cpi_latest.rss | https://blsmon1.bls.gov/feed/ | US consumer-price releases |
| US Bureau of Labor Statistics — Employment Situation | https://blsmon1.bls.gov/feed/empsit.rss | https://blsmon1.bls.gov/feed/ | US employment report releases |
| US Energy Information Administration — Today in Energy | https://www.eia.gov/rss/todayinenergy.xml | https://www.eia.gov/tools/rssfeeds/ | Energy market analysis and data context |
| US Energy Information Administration — Press releases | https://www.eia.gov/rss/press_rss.xml | https://www.eia.gov/tools/rssfeeds/ | Official US energy releases |
| Bank for International Settlements | https://www.bis.org/doclist/all_pressrels.rss | https://www.bis.org/rss | International central-bank and financial-system releases |
| Bank of Japan — What's New | https://www.boj.or.jp/en/rss/whatsnew.xml | https://www.boj.or.jp/en/tips.htm | Japan central-bank website updates (official RSS documented by BOJ) |
| Reserve Bank of Australia — Media Releases | https://www.rba.gov.au/rss/rss-cb-media-releases.xml | https://www.rba.gov.au/rss/ | Australia central-bank media releases |
| Bank of Canada — Press Releases | https://www.bankofcanada.ca/content_type/press-releases/feed/ | https://www.bankofcanada.ca/rss-feeds/ | Canada central-bank press releases |
| US Securities and Exchange Commission — Press Releases | https://www.sec.gov/rss/news/press.xml | https://www.sec.gov/files/about/secrss.shtml | US securities regulator press releases |
| Eurostat — Economy and Finance News Releases | https://ec.europa.eu/eurostat/en/search?_estatsearchportlet_WAR_estatsearchportlet_collection=CAT_PREREL&_estatsearchportlet_WAR_estatsearchportlet_theme=PER_ECOFIN&p_p_id=estatsearchportlet_WAR_estatsearchportlet&p_p_lifecycle=2&p_p_mode=view&p_p_resource_id=atom&p_p_state=maximized | https://ec.europa.eu/eurostat/web/rss/ | Euro area / EU economic and financial statistical news releases (Atom) |
| US Bureau of Labor Statistics — Release calendar | https://www.bls.gov/schedule/news_release/bls.ics | https://www.bls.gov/schedule/ | US scheduled economic releases (iCalendar) |

Official provider pages are linked so maintainers can verify endpoints if providers change them. The Bank of Japan, Reserve Bank of Australia, Bank of Canada, SEC and Eurostat document or link the active feed endpoints on their own websites. The app records each RSS/Atom source's last checked time, last successful poll, result count and latest issue in the local source-health panel. An endpoint listed here is not guaranteed to be available on every poll; its live status is shown by the app.

## Additional official discovery directories (not yet polled)

- Federal Reserve: https://www.federalreserve.gov/feeds/feeds.htm
- ECB: https://www.ecb.europa.eu/home/html/rss.en.html
- SEC APIs and EDGAR: https://www.sec.gov/edgar/sec-api-documentation
- US Bureau of Labor Statistics: https://www.bls.gov/bls/newsrels.htm
- US Bureau of Economic Analysis: https://www.bea.gov/news
- Eurostat: https://ec.europa.eu/eurostat/news
- Bank for International Settlements: https://www.bis.org/press/index.htm
- IMF: https://www.imf.org/en/News
- World Bank: https://www.worldbank.org/en/news
- Financial Conduct Authority: https://www.fca.org.uk/news

These are discovery pages, not asserted feed endpoints. Add a source to the active collector only after confirming its current machine-readable feed/API, terms, attribution requirements and parser behavior.

## Aggregator

GDELT: https://www.gdeltproject.org/  
GDELT is broad headline discovery, not verification. Results may be incomplete, duplicated, delayed or mismatched. Open the publisher's original report.

## Source acceptance checklist

1. Prefer primary institutions, regulators, exchanges, statistical agencies and named publishers.
2. Confirm the endpoint on the publisher's own site.
3. Record publisher, endpoint, coverage, access date, format, update frequency and terms.
4. Test endpoint and parser before enabling it.
5. Store only metadata and short feed summaries needed for discovery; link readers to publishers.
6. Do not scrape paywalls, bypass access controls or republish full copyrighted articles/media.
7. Monitor failures and stale feeds; a configured URL is not proof of feed health.
