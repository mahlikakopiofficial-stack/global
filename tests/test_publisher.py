import unittest

import publisher


class MajorNewsQualificationTests(unittest.TestCase):
    def test_accepts_major_official_policy_headline(self):
        article = {
            "title": "Federal Reserve announces interest rate decision",
            "url": "https://www.federalreserve.gov/newsevents/pressreleases/monetary2026.htm",
            "category": "Central Banks",
        }
        self.assertTrue(publisher.is_major_official_news(article))
        package = publisher.build_major_news_package(article)
        self.assertEqual(package["status"], "needs_editor_review")
        self.assertIn(article["url"], package["caption"])
        self.assertIn("not investment advice", package["caption"].lower())

    def test_rejects_non_official_or_routine_headlines(self):
        self.assertFalse(publisher.is_major_official_news({
            "title": "Interest rate decision announced",
            "url": "https://random-blog.example/news",
            "category": "Central Banks",
        }))
        self.assertFalse(publisher.is_major_official_news({
            "title": "Weekly market commentary",
            "url": "https://www.federalreserve.gov/example",
            "category": "Central Banks",
        }))

    def test_price_brief_labels_crypto_and_dated_fx_correctly(self):
        pack = publisher.build_market_brief(
            [{"base": "BTC", "last_price": 91000, "price_change_percent_24h": 2.1,
              "source_url": "https://data-api.binance.vision/api/v3/ticker/24hr"}],
            [{"base": "USD", "quote": "KWD", "rate": 0.306, "rate_date": "2026-12-03"}],
            "2026-12-04T10:00:00+00:00",
        )
        self.assertIn("BTC/USDT: 91,000", pack["caption"])
        self.assertIn("24h change: +2.10%", pack["caption"])
        self.assertIn("USD/KWD", pack["caption"])
        self.assertIn("NOT LIVE DEALER QUOTES", pack["caption"])
        self.assertEqual(pack["platforms"], ["instagram", "youtube"])
        self.assertIn("not investment advice", pack["video_script"].lower())

    def test_empty_market_brief_is_rejected(self):
        with self.assertRaises(ValueError):
            publisher.build_market_brief([], [])


if __name__ == "__main__":
    unittest.main()
