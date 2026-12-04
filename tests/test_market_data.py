import unittest

import market_data


class FrankfurterParserTests(unittest.TestCase):
    def test_parses_valid_rates_and_ignores_invalid_rows(self):
        payload = [
            {"date": "2026-12-03", "base": "USD", "quote": "KWD", "rate": 0.306},
            {"date": "2026-12-03", "base": "USD", "quote": "EUR", "rate": 0.91},
            {"date": "bad-date", "base": "USD", "quote": "GBP", "rate": 0.8},
            {"date": "2026-12-03", "base": "USD", "quote": "JPY", "rate": -3},
            {"date": "2026-12-03", "base": "EUR", "quote": "USD", "rate": 1.1},
        ]
        result = market_data.parse_frankfurter(payload, "USD")
        self.assertEqual([x["quote"] for x in result], ["KWD", "EUR"])
        self.assertEqual(result[0]["data_type"], "reference")

    def test_rejects_unexpected_frankfurter_shape(self):
        with self.assertRaises(ValueError):
            market_data.parse_frankfurter({"rates": {}}, "USD")


class AssetReferenceTests(unittest.TestCase):
    def test_fetches_supported_assets_and_records_partial_coverage(self):
        def fake_request(url, timeout=15):
            code = url.rsplit("/", 2)[-2].upper()
            if code in ("XAU", "BTC"):
                return {"date": "2026-12-03", "base": code, "quote": "USD",
                        "rate": 3900.0 if code == "XAU" else 91000.0}
            raise ValueError("Not currently available")

        from unittest.mock import patch
        with patch.object(market_data, "_request", side_effect=fake_request):
            result = market_data.fetch_asset_reference_rates()

        self.assertEqual([x["base"] for x in result["records"]], ["XAU", "BTC"])
        self.assertEqual(result["records"][0]["asset_label"], "Gold (per troy ounce)")
        self.assertEqual(result["records"][0]["data_type"], "asset_reference")
        self.assertEqual(len(result["errors"]), 4)

    def test_raises_when_no_asset_reference_is_available(self):
        from unittest.mock import patch
        with patch.object(market_data, "_request", side_effect=ValueError("Unavailable")):
            with self.assertRaises(ValueError):
                market_data.fetch_asset_reference_rates()


class BinanceTickerParserTests(unittest.TestCase):
    def test_parses_configured_public_spot_tickers(self):
        payload = [{
            "symbol": "BTCUSDT", "lastPrice": "91000.5",
            "priceChangePercent": "2.25", "highPrice": "92000",
            "lowPrice": "89500", "volume": "1234.5", "quoteVolume": "110000000",
            "closeTime": 1796385600000,
        }, {
            "symbol": "UNSUPPORTEDUSDT", "lastPrice": "1",
            "priceChangePercent": "0", "highPrice": "1", "lowPrice": "1",
            "volume": "1", "quoteVolume": "1", "closeTime": 1796385600000,
        }]
        records = market_data.parse_binance_24h_tickers(payload)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["symbol"], "BTCUSDT")
        self.assertEqual(records[0]["base"], "BTC")
        self.assertEqual(records[0]["quote"], "USDT")
        self.assertEqual(records[0]["last_price"], 91000.5)
        self.assertEqual(records[0]["price_change_percent_24h"], 2.25)
        self.assertEqual(records[0]["provider"], "Binance Spot public market data")
        self.assertEqual(records[0]["data_type"], "exchange_spot_24h")

    def test_rejects_invalid_ticker_values_and_unexpected_response(self):
        with self.assertRaises(ValueError):
            market_data.parse_binance_24h_tickers({"symbol": "BTCUSDT"})
        result = market_data.parse_binance_24h_tickers([{
            "symbol": "BTCUSDT", "lastPrice": "nan", "priceChangePercent": "1",
            "highPrice": "2", "lowPrice": "1", "volume": "1", "quoteVolume": "1",
            "closeTime": 1796385600000,
        }])
        self.assertEqual(result, [])


class BLSParserTests(unittest.TestCase):
    def test_selects_latest_month_not_annual_average(self):
        payload = {
            "status": "REQUEST_SUCCEEDED",
            "message": [],
            "Results": {"series": [{
                "seriesID": "LNS14000000",
                "data": [
                    {"year": "2026", "period": "M13", "periodName": "Annual", "value": "4.1", "footnotes": []},
                    {"year": "2026", "period": "M01", "periodName": "January", "value": "4.2", "footnotes": []},
                    {"year": "2026", "period": "M02", "periodName": "February", "value": "4.0",
                     "footnotes": [{"text": "Preliminary."}]},
                    {"year": "2025", "period": "M12", "periodName": "December", "value": "4.3", "footnotes": []},
                ]
            }]}
        }
        result = market_data.parse_bls(payload)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["period"], "2026 February")
        self.assertEqual(result[0]["value"], 4.0)
        self.assertIn("Preliminary", result[0]["footnote"])

    def test_rejects_failed_bls_request(self):
        with self.assertRaises(ValueError):
            market_data.parse_bls({"status": "REQUEST_FAILED", "message": ["invalid"]})


if __name__ == "__main__":
    unittest.main()
