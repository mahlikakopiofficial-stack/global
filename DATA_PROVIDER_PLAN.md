# MAHLIKA market-data provider plan

This plan is informational only. The app must not provide trading signals, order entry, personalised investment advice or execution.

## Foreign exchange reference rates — integrated

The dashboard now fetches and stores dated USD-base reference rates from Frankfurter v2. The app labels these reference rates and does not call them live broker quotes or executable prices.



Provider: Frankfurter API  
Documentation: https://frankfurter.dev/  
API: https://api.frankfurter.dev/v2/rates  
Authentication: no API key required according to provider documentation.  
Data character: reference rates from central banks and other official sources; not broker bid/ask prices and not a live dealing feed.  
Implementation rule: cache results, show the observation date, base/quote currency and provider attribution. Never label a reference rate as an executable exchange rate.

## US macroeconomic series — integrated

The dashboard now fetches the latest selected monthly observations for the US unemployment rate and CPI-U from BLS API v1. It keeps observation periods, footnotes and provider attribution. This is US-only historical macro data, not real-time data.



Provider: US Bureau of Labor Statistics Public Data API  
Documentation: https://www.bls.gov/developers/  
API FAQs and limits: https://www.bls.gov/developers/api_FAQs.htm  
Version 1.0 is available without registration but has lower limits (25 daily queries, 25 series per query, up to 10 years). Version 2.0 requires registration.  
Implementation rule: only request specific public series; store series ID, units, seasonal adjustment, period, release/observation date and source. A release calendar is not the same as the observation series.

## Selected metals and digital assets — integrated reference panel

The dashboard now queries Frankfurter's documented v2 single-rate endpoint for a short, explicit list:
- Gold (XAU) and silver (XAG), quoted as USD per troy ounce.
- Bitcoin (BTC), Ethereum (ETH), Solana (SOL) and XRP, quoted as USD per unit when the provider has a dated reference value.

This is a **dated reference panel**, not exchange spot prices, broker quotes or a tradeable price feed. The collector stores the quote date and provider separately from the FX currency table. Unsupported or unavailable asset codes are reported as partial-source issues and are not replaced with a guessed value.

Frankfurter says metal prices are published by several central-bank sources. It limits crypto references to a small number of assets with CME futures or CME CF reference rates, and only a few sources carry those series, so crypto coverage is thin. Documentation: https://frankfurter.dev/ and https://frankfurter.dev/currencies/xau/.

## Wider crypto coverage — not selected

A wider crypto list requires a provider whose licence permits public media display and redistribution. A free API plan is not automatically a public redistribution licence. Do not add providers or publish their data until permitted use is confirmed.

Provider: CoinGecko API  
Documentation: https://docs.coingecko.com/  
Pricing and limits: https://www.coingecko.com/en/api/pricing  
The provider describes a free Demo tier with a monthly request cap and API key. Public unauthenticated rate limits can vary.  
Implementation rule: do not silently register an account or store an API key in GitHub. If later used, cache results, display provider and retrieval timestamp, document plan limits, and avoid presenting the quote as a recommendation.

## Equities and commodities

No dependable, rights-cleared, free global real-time feed has been selected for this build. Many free endpoints are delayed, limited, unofficial or restricted to personal/non-commercial use. Do not wire a random CSV endpoint into the newsroom and call it live market data.

Before selecting a provider, record: exchanges/instruments covered, delay, update frequency, redistribution rights, attribution, rate limits, reliability, commercial-use terms and whether a key is required.

## Data quality requirements

Every observation must include:
- instrument name and symbol/contract
- asset class and exchange/market where relevant
- value, currency and unit
- observation timestamp and timezone
- provider and original data link
- live/delayed/daily/reference label
- retrieval time and stale-data indicator

Never combine values from different providers or timestamps without identifying the difference. If a provider is unavailable or a quote is stale, show “unavailable” rather than inventing or carrying forward a value without a stale label.
