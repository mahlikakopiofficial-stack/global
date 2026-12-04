"""Free public reference and macro data adapters for MAHLIKA.

These are informational data sources, not executable market prices or trading signals.
"""
import json
import math
import urllib.request
import urllib.error
from urllib.parse import quote
from datetime import datetime, timezone
from typing import Any

FRANKFURTER_URL = "https://api.frankfurter.dev/v2/rates"
FRANKFURTER_RATE_URL = "https://api.frankfurter.dev/v2/rate"
BLS_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BINANCE_TICKER_URL = "https://data-api.binance.vision/api/v3/ticker/24hr"
CRYPTO_SPOT_SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
FX_BASE = "USD"
FX_QUOTES = ("EUR", "GBP", "JPY", "KWD", "PHP", "CHF", "CAD", "AUD", "NZD", "SGD", "HKD", "INR")
REFERENCE_ASSETS = {
    "XAU": {"label": "Gold (per troy ounce)", "asset_class": "Precious metal"},
    "XAG": {"label": "Silver (per troy ounce)", "asset_class": "Precious metal"},
    "BTC": {"label": "Bitcoin", "asset_class": "Digital asset"},
    "ETH": {"label": "Ethereum", "asset_class": "Digital asset"},
    "SOL": {"label": "Solana", "asset_class": "Digital asset"},
    "XRP": {"label": "XRP", "asset_class": "Digital asset"},
}
BLS_SERIES = {
    "LNS14000000": {"label": "US unemployment rate", "unit": "percent", "source": "US Bureau of Labor Statistics"},
    "CUSR0000SA0": {"label": "US CPI-U, seasonally adjusted", "unit": "index points", "source": "US Bureau of Labor Statistics"},
}


def _request(url: str, data: bytes | None = None, content_type: str = "application/json", timeout: int = 15) -> Any:
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": "MAHLIKA-Educational-Media/1.0",
            "Accept": "application/json",
            "Content-Type": content_type,
        },
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(1_000_000)
    return json.loads(raw.decode("utf-8", "replace"))


def parse_frankfurter(payload: Any, base: str = FX_BASE) -> list[dict]:
    """Validate Frankfurter v2 rows; return dated reference-rate records."""
    if not isinstance(payload, list):
        raise ValueError("Frankfurter response was not a list.")
    records = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        item_base = str(item.get("base", "")).upper()
        quote = str(item.get("quote", "")).upper()
        date = str(item.get("date", ""))
        try:
            value = float(item.get("rate"))
            datetime.strptime(date, "%Y-%m-%d")
        except (TypeError, ValueError):
            continue
        if item_base != base or len(quote) != 3 or not quote.isalpha():
            continue
        if not math.isfinite(value) or value <= 0:
            continue
        records.append({
            "base": item_base,
            "quote": quote,
            "rate": value,
            "rate_date": date,
            "provider": "Frankfurter (multi-provider reference rates)",
            "source_url": "https://frankfurter.dev/",
            "data_type": "reference",
        })
    return records


def fetch_fx_rates(timeout: int = 15) -> list[dict]:
    quotes = ",".join(FX_QUOTES)
    url = FRANKFURTER_URL + "?base=" + FX_BASE + "&quotes=" + quotes
    payload = _request(url, timeout=timeout)
    records = parse_frankfurter(payload, FX_BASE)
    if not records:
        raise ValueError("Frankfurter returned no valid USD reference rates.")
    return records


def fetch_asset_reference_rates(timeout: int = 15) -> dict:
    """Fetch selected daily metal/crypto reference pairs; skip codes without a current reference."""
    records = []
    errors = []
    for base, metadata in REFERENCE_ASSETS.items():
        url = f"{FRANKFURTER_RATE_URL}/{base.lower()}/usd"
        try:
            payload = _request(url, timeout=timeout)
            parsed = parse_frankfurter([payload], base)
            if not parsed:
                errors.append(base + ": no dated USD reference rate returned")
                continue
            item = parsed[0]
            item["data_type"] = "asset_reference"
            item["asset_label"] = metadata["label"]
            item["asset_class"] = metadata["asset_class"]
            records.append(item)
        except Exception as exc:
            errors.append(base + ": " + str(exc)[:180])
    if not records:
        raise ValueError("Frankfurter returned no valid selected asset reference rates.")
    return {"records": records, "errors": errors}



def parse_binance_24h_tickers(payload: Any) -> list[dict]:
    """Validate public Binance Spot 24-hour ticker records for configured symbols."""
    if not isinstance(payload, list):
        raise ValueError("Binance ticker response was not a list.")
    out = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        symbol = str(item.get("symbol", "")).upper()
        if symbol not in CRYPTO_SPOT_SYMBOLS:
            continue
        try:
            price = float(item.get("lastPrice"))
            change = float(item.get("priceChangePercent"))
            high = float(item.get("highPrice"))
            low = float(item.get("lowPrice"))
            volume = float(item.get("volume"))
            quote_volume = float(item.get("quoteVolume"))
            close_ms = int(item.get("closeTime"))
            observed = datetime.fromtimestamp(close_ms / 1000, timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError, OSError):
            continue
        numeric = (price, change, high, low, volume, quote_volume)
        if not all(math.isfinite(value) for value in numeric):
            continue
        if price <= 0 or high <= 0 or low <= 0 or volume < 0 or quote_volume < 0:
            continue
        out.append({
            "symbol": symbol,
            "base": symbol[:-4],
            "quote": "USDT",
            "last_price": price,
            "price_change_percent_24h": change,
            "high_price_24h": high,
            "low_price_24h": low,
            "base_volume_24h": volume,
            "quote_volume_24h": quote_volume,
            "observed_at": observed,
            "provider": "Binance Spot public market data",
            "source_url": BINANCE_TICKER_URL,
            "data_type": "exchange_spot_24h",
        })
    return out


def fetch_crypto_spot_tickers(timeout: int = 15) -> list[dict]:
    """Fetch public 24-hour spot tickers. No trading endpoints or credentials are used."""
    symbols = quote(json.dumps(list(CRYPTO_SPOT_SYMBOLS), separators=(",", ":")))
    payload = _request(BINANCE_TICKER_URL + "?symbols=" + symbols, timeout=timeout)
    records = parse_binance_24h_tickers(payload)
    if not records:
        raise ValueError("Binance returned no valid configured Spot ticker records.")
    return records

def parse_bls(payload: Any) -> list[dict]:
    """Parse only the newest observation returned for each configured BLS series."""
    if not isinstance(payload, dict) or payload.get("status") != "REQUEST_SUCCEEDED":
        message = payload.get("message", []) if isinstance(payload, dict) else []
        raise ValueError("BLS request did not succeed: " + "; ".join(map(str, message))[:300])
    results = payload.get("Results", {}).get("series", [])
    out = []
    for series in results:
        series_id = str(series.get("seriesID", ""))
        meta = BLS_SERIES.get(series_id)
        if not meta:
            continue
        observations = series.get("data", [])
        if not observations:
            continue
        # BLS normally returns newest first. Sort explicitly to avoid relying on order.
        def period_key(row):
            year = int(row.get("year", 0))
            period = str(row.get("period", ""))
            digits = "".join(ch for ch in period if ch.isdigit())
            number = int(digits or 0)
            # Configured BLS series are monthly; exclude annual-average M13 rows.
            if not period.startswith("M") or not 1 <= number <= 12:
                return year, -1
            return year, number
        latest = max(observations, key=period_key)
        try:
            value = float(latest.get("value"))
            year = int(latest.get("year"))
        except (TypeError, ValueError):
            continue
        if not math.isfinite(value):
            continue
        period = str(latest.get("period", ""))
        period_name = str(latest.get("periodName", period))
        footnotes = latest.get("footnotes", [])
        note = "; ".join(str(x.get("text", "")) for x in footnotes if isinstance(x, dict) and x.get("text"))
        out.append({
            "series_id": series_id,
            "label": meta["label"],
            "unit": meta["unit"],
            "value": value,
            "period": year if period in ("M13", "A01") else f"{year} {period_name}",
            "observation_year": year,
            "observation_period": period,
            "footnote": note,
            "provider": meta["source"],
            "source_url": "https://www.bls.gov/developers/",
            "data_type": "official_historical_macro",
        })
    if not out:
        raise ValueError("BLS response contained no valid observations for configured series.")
    return out


def fetch_bls_indicators(timeout: int = 20) -> list[dict]:
    payload = json.dumps({"seriesid": list(BLS_SERIES)}).encode("utf-8")
    return parse_bls(_request(BLS_URL, data=payload, timeout=timeout))


def fetched_at() -> str:
    return datetime.now(timezone.utc).isoformat()
