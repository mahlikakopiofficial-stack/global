"""MAHLIKA's data-led content preparation rules.

This module prepares attributed, educational social post packages. It does not publish,
generate investment recommendations, or treat headlines as verified full-text reporting.
"""
from __future__ import annotations

import hashlib
from urllib.parse import urlparse
from datetime import datetime, timezone

DISCLAIMER = "For information and education only; not investment advice."
PLATFORMS = ("instagram", "youtube")

OFFICIAL_NEWS_HOSTS = (
    "federalreserve.gov", "ecb.europa.eu", "bankofengland.co.uk", "boj.or.jp",
    "rba.gov.au", "bankofcanada.ca", "bis.org", "bls.gov", "bea.gov",
    "eia.gov", "sec.gov", "imf.org", "worldbank.org", "ec.europa.eu",
)
MAJOR_TERMS = (
    "interest rate", "rate decision", "monetary policy", "policy rate",
    "inflation", "consumer price index", "cpi", "employment situation",
    "jobs report", "unemployment", "gross domestic product", "gdp",
    "central bank", "emergency announcement", "financial stability",
    "market-wide", "systemic risk", "oil supply",
)


def _official_source(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_NEWS_HOSTS)


def is_major_official_news(article: dict) -> bool:
    """Conservative candidate filter; 'candidate' does not mean independently verified."""
    title = str(article.get("title") or "").strip().lower()
    url = str(article.get("url") or "")
    category = str(article.get("category") or "").strip().lower()
    eligible_categories = {
        "central banks", "economic data", "energy and commodities",
        "regulation and markets", "global finance",
    }
    if not title or not _official_source(url) or category not in eligible_categories:
        return False
    return any(term in title for term in MAJOR_TERMS)


def _stamp(value: str | None = None) -> str:
    if value:
        return str(value)
    return datetime.now(timezone.utc).isoformat()


def build_market_brief(crypto_rows: list[dict], fx_rows: list[dict],
                       observed_at: str | None = None) -> dict:
    """Create a compact, sourced market brief from current crypto and dated FX records."""
    stamp = _stamp(observed_at)
    lines = ["MAHLIKA | CRYPTO & FOREX MARKET BRIEF", ""]
    script_lines = ["Here is the latest MAHLIKA crypto and forex data brief."]
    source_lines = []
    if crypto_rows:
        lines.append("CRYPTO — BINANCE SPOT 24-HOUR SNAPSHOT")
        for row in crypto_rows:
            base = str(row.get("base") or row.get("symbol", "")).replace("USDT", "")
            price = float(row["last_price"])
            change = float(row["price_change_percent_24h"])
            sign = "+" if change >= 0 else ""
            lines.append(f"{base}/USDT: {price:,.6g} USDT | 24h change: {sign}{change:.2f}%")
            script_lines.append(
                f"{base} against USDT is {price:,.6g}, with a 24-hour change of {sign}{change:.2f} percent."
            )
            source_lines.append(str(row.get("source_url") or "https://developers.binance.com/"))
    if fx_rows:
        lines.extend(["", "FOREX — DATED REFERENCE RATES (NOT LIVE DEALER QUOTES)"])
        preferred = ("EUR", "GBP", "JPY", "KWD", "PHP", "CHF")
        selected = [r for r in fx_rows if r.get("base") == "USD" and r.get("quote") in preferred]
        for row in selected:
            lines.append(f"USD/{row['quote']}: {float(row['rate']):,.6g} | reference date: {row['rate_date']}")
        if selected:
            script_lines.append("Foreign exchange values shown are dated reference rates, not live trading quotes.")
            source_lines.append("https://frankfurter.dev/")
    if not crypto_rows and not fx_rows:
        raise ValueError("No validated market records are available for a publishing brief.")
    lines.extend(["", f"Snapshot generated: {stamp}", DISCLAIMER,
                  "Sources: Binance Spot public market data; Frankfurter daily reference rates."])
    script_lines.extend([
        "These figures are data snapshots, not trading signals or recommendations.",
        "Check the source timestamps before comparing prices.",
        DISCLAIMER,
    ])
    return {
        "content_type": "market_brief",
        "content_key": hashlib.sha256(("market_brief|" + stamp[:13]).encode("utf-8")).hexdigest(),
        "title": "Crypto & Forex Market Brief | MAHLIKA",
        "caption": "\n".join(lines),
        "video_script": "\n".join(script_lines),
        "source_urls": sorted(set(source_lines)),
        "platforms": list(PLATFORMS),
        "observed_at": stamp,
        "status": "awaiting_media_and_account_setup",
    }


def build_major_news_package(article: dict) -> dict:
    """Build a review-required package for an official-source news candidate."""
    if not is_major_official_news(article):
        raise ValueError("Story does not meet MAHLIKA's official major-news candidate rules.")
    title = str(article["title"]).strip()
    source = str(article.get("source") or "Official publisher")
    url = str(article["url"])
    stamp = _stamp()
    key_material = "major_news|" + url
    caption = (
        "MAHLIKA | MAJOR ECONOMIC / POLICY UPDATE\n\n"
        + title + "\n\n"
        + "Publisher: " + source + "\n"
        + "This is an official-source headline alert. Read the original release for the full details.\n"
        + url + "\n\n" + DISCLAIMER
    )
    script = (
        "MAHLIKA major update.\n"
        + source + " has published this headline: " + title + ".\n"
        + "We are sharing the official headline only. Open the original release for context, figures and any revisions.\n"
        + DISCLAIMER
    )
    return {
        "content_type": "major_news",
        "content_key": hashlib.sha256(key_material.encode("utf-8")).hexdigest(),
        "title": title[:95] + ("…" if len(title) > 95 else ""),
        "caption": caption,
        "video_script": script,
        "source_urls": [url],
        "platforms": list(PLATFORMS),
        "observed_at": stamp,
        "status": "needs_editor_review",
    }
