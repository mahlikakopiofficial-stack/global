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
