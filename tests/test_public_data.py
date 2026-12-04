import os
import tempfile
import unittest
from unittest.mock import patch

import app


class PublicDataIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = app.DB
        app.DB = os.path.join(self.temp.name, "test_mahlika.db")
        app.db_connect().close()

    def tearDown(self):
        app.DB = self.old_db
        self.temp.cleanup()

    def fake_fx(self):
        return [{
            "base": "USD", "quote": "KWD", "rate": 0.306,
            "rate_date": "2026-12-03", "provider": "Test FX",
            "source_url": "https://example.com/fx", "data_type": "reference",
        }]

    def fake_assets(self):
        return {
            "records": [{
                "base": "XAU", "quote": "USD", "rate": 3900.0,
                "rate_date": "2026-12-03", "provider": "Test Frankfurter",
                "source_url": "https://example.com/assets", "data_type": "asset_reference",
                "asset_label": "Gold (per troy ounce)", "asset_class": "Precious metal",
            }],
            "errors": [],
        }

    def fake_macro(self):
        return [{
            "series_id": "LNS14000000", "label": "US unemployment rate",
            "unit": "percent", "value": 4.1, "period": "2026 November",
            "observation_year": 2026, "observation_period": "M11",
            "footnote": "", "provider": "Test BLS",
            "source_url": "https://example.com/bls",
            "data_type": "official_historical_macro",
        }]

    def fake_calendar(self):
        return [{
            "uid": "test-event-1", "summary": "Test release",
            "start_utc": "2099-01-01T13:30:00+00:00",
            "start_local": "2099-01-01T08:30:00-05:00",
            "timezone": "America/New_York", "country": "United States",
            "classification": "PFEI", "status": "CONFIRMED",
            "description": "", "event_url": "https://example.com/release",
            "source": "US Bureau of Labor Statistics", "source_url": "https://example.com/calendar",
        }]

    def test_refresh_persists_all_public_data_categories(self):
        with patch.object(app.market_data, "fetch_fx_rates", side_effect=self.fake_fx), \
             patch.object(app.market_data, "fetch_asset_reference_rates", side_effect=self.fake_assets), \
             patch.object(app.market_data, "fetch_bls_indicators", side_effect=self.fake_macro), \
             patch.object(app.economic_calendar, "fetch_bls_calendar", side_effect=self.fake_calendar):
            result = app.refresh_public_data(force=True)

        self.assertEqual(result["fx"], 1)
        self.assertEqual(result["assets"], 1)
        self.assertEqual(result["macro"], 1)
        self.assertEqual(result["calendar"], 1)
        self.assertEqual(result["errors"], [])
        self.assertEqual(app.rows("SELECT quote FROM fx_rates")[0]["quote"], "KWD")
        self.assertEqual(app.rows("SELECT base FROM asset_rates")[0]["base"], "XAU")
        self.assertEqual(app.rows("SELECT value FROM macro_indicators")[0]["value"], 4.1)
        self.assertEqual(app.rows("SELECT status FROM calendar_events")[0]["status"], "CONFIRMED")
        self.assertEqual(app.rows("SELECT quote FROM market_history WHERE base='USD'")[0]["quote"], "KWD")
        self.assertEqual(app.rows("SELECT label FROM market_history WHERE base='XAU'")[0]["label"], "Gold (per troy ounce)")

    def test_migrates_legacy_calendar_database(self):
        legacy_path = os.path.join(self.temp.name, "legacy.db")
        import sqlite3
        db = sqlite3.connect(legacy_path)
        db.execute("""CREATE TABLE calendar_events(
            uid TEXT PRIMARY KEY, summary TEXT NOT NULL, start_utc TEXT NOT NULL,
            start_local TEXT NOT NULL, timezone TEXT NOT NULL, country TEXT NOT NULL,
            classification TEXT NOT NULL, description TEXT DEFAULT '',
            source TEXT NOT NULL, source_url TEXT NOT NULL, fetched_at TEXT NOT NULL)""")
        db.commit()
        db.close()

        current_db = app.DB
        try:
            app.DB = legacy_path
            migrated = app.db_connect()
            columns = {row[1] for row in migrated.execute("PRAGMA table_info(calendar_events)")}
            migrated.close()
        finally:
            app.DB = current_db

        self.assertIn("status", columns)
        self.assertIn("event_url", columns)

    def test_calendar_refresh_removes_withdrawn_items(self):
        replacement = dict(self.fake_calendar()[0])
        replacement["uid"] = "test-event-2"
        replacement["summary"] = "Replacement release"
        with patch.object(app.market_data, "fetch_fx_rates", side_effect=self.fake_fx), \
             patch.object(app.market_data, "fetch_asset_reference_rates", side_effect=self.fake_assets), \
             patch.object(app.market_data, "fetch_bls_indicators", side_effect=self.fake_macro), \
             patch.object(app.economic_calendar, "fetch_bls_calendar",
                          side_effect=[self.fake_calendar(), [replacement]]):
            app.refresh_public_data(force=True)
            second = app.refresh_public_data(force=True)

        rows = app.rows("SELECT uid FROM calendar_events ORDER BY uid")
        self.assertEqual([row["uid"] for row in rows], ["test-event-2"])
        self.assertEqual(second["calendar"], 1)

    def test_force_refresh_does_not_bypass_bls_daily_cooldown(self):
        with patch.object(app.market_data, "fetch_fx_rates", side_effect=self.fake_fx) as fx, \
             patch.object(app.market_data, "fetch_asset_reference_rates", side_effect=self.fake_assets) as assets, \
             patch.object(app.market_data, "fetch_bls_indicators", side_effect=self.fake_macro) as macro, \
             patch.object(app.economic_calendar, "fetch_bls_calendar", side_effect=self.fake_calendar) as calendar:
            app.refresh_public_data(force=True)
            second = app.refresh_public_data(force=True)

        self.assertEqual(macro.call_count, 1)
        self.assertEqual(fx.call_count, 2)
        self.assertEqual(assets.call_count, 2)
        self.assertEqual(calendar.call_count, 2)
        self.assertIn("macro", second["skipped"])

    def test_dashboard_displays_asset_reference_data_separately(self):
        with patch.object(app.market_data, "fetch_fx_rates", side_effect=self.fake_fx), \
             patch.object(app.market_data, "fetch_asset_reference_rates", side_effect=self.fake_assets), \
             patch.object(app.market_data, "fetch_bls_indicators", side_effect=self.fake_macro), \
             patch.object(app.economic_calendar, "fetch_bls_calendar", side_effect=self.fake_calendar):
            app.refresh_public_data(force=True)
        page = app.page("test message", "csrf")
        self.assertIn("Selected metal and digital-asset reference rates", page)
        self.assertIn("Gold (per troy ounce)", page)
        self.assertIn("USD per troy ounce", page)
        self.assertIn("Not live exchange quotes", page)

    def test_dashboard_labels_reference_data_and_us_calendar(self):
        with patch.object(app.market_data, "fetch_fx_rates", side_effect=self.fake_fx), \
             patch.object(app.market_data, "fetch_asset_reference_rates", side_effect=self.fake_assets), \
             patch.object(app.market_data, "fetch_bls_indicators", side_effect=self.fake_macro), \
             patch.object(app.economic_calendar, "fetch_bls_calendar", side_effect=self.fake_calendar):
            app.refresh_public_data(force=True)
        page = app.page("test message", "csrf")
        self.assertIn("not live broker quotes", page)
        self.assertIn("US economic release calendar", page)
        self.assertIn("PFEI", page)
        self.assertIn("2099-01-01", page)


    def test_dashboard_auto_refreshes_and_renders_dated_reference_chart(self):
        db = app.db_connect()
        app.save_article(db, "https://example.com/bitcoin", "Bitcoin market overview",
                         "Example publisher", "2026-12-04", "Crypto")
        db.execute("""INSERT INTO market_history(base,quote,label,asset_class,rate,rate_date,provider,captured_at)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   ("BTC", "USD", "Bitcoin", "Digital asset", 90000.0,
                    "2026-12-02", "Test provider", "2026-12-02T00:00:00+00:00"))
        db.execute("""INSERT INTO market_history(base,quote,label,asset_class,rate,rate_date,provider,captured_at)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   ("BTC", "USD", "Bitcoin", "Digital asset", 91000.0,
                    "2026-12-03", "Test provider", "2026-12-03T00:00:00+00:00"))
        db.commit()
        db.close()

        page = app.page()
        self.assertIn('http-equiv="refresh" content="60"', page)
        self.assertIn("News by topic", page)
        self.assertIn("Market reference charts", page)
        self.assertIn("Bitcoin / USD", page)
        self.assertIn("<polyline", page)
        self.assertIn("Latest headlines", page)


    def test_crypto_refresh_persists_spot_snapshots(self):
        record = {
            "symbol": "BTCUSDT", "base": "BTC", "quote": "USDT",
            "last_price": 91000.0, "price_change_percent_24h": 2.1,
            "high_price_24h": 92000.0, "low_price_24h": 89000.0,
            "base_volume_24h": 1200.0, "quote_volume_24h": 109200000.0,
            "observed_at": "2026-12-04T09:00:00+00:00",
            "provider": "Binance Spot public market data",
            "source_url": "https://data-api.binance.vision/api/v3/ticker/24hr",
        }
        with patch.object(app.market_data, "fetch_crypto_spot_tickers", return_value=[record]):
            result = app.refresh_crypto_market_data(force=True)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(app.rows("SELECT symbol FROM crypto_market")[0]["symbol"], "BTCUSDT")
        self.assertEqual(app.rows("SELECT last_price FROM crypto_history")[0]["last_price"], 91000.0)

    def test_prepare_queue_deduplicates_market_briefs_and_official_news(self):
        db = app.db_connect()
        app.save_article(db, "https://www.federalreserve.gov/newsevents/pressreleases/monetary2026.htm",
                         "Federal Reserve announces interest rate decision", "Federal Reserve",
                         "2026-12-04", "Central Banks")
        db.execute("""INSERT INTO crypto_market(symbol,base,quote,last_price,price_change_percent_24h,
                      high_price_24h,low_price_24h,base_volume_24h,quote_volume_24h,observed_at,
                      provider,source_url,fetched_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   ("BTCUSDT","BTC","USDT",91000.0,2.1,92000.0,89000.0,1200.0,109200000.0,
                    "2026-12-04T09:00:00+00:00","Binance Spot public market data",
                    "https://data-api.binance.vision/api/v3/ticker/24hr","2026-12-04T09:00:00+00:00"))
        db.execute("""INSERT INTO fx_rates(base,quote,rate,rate_date,provider,source_url,data_type,fetched_at)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   ("USD","KWD",0.306,"2026-12-03","Test FX","https://example.com/fx",
                    "reference","2026-12-04T09:00:00+00:00"))
        db.commit()
        db.close()

        first = app.prepare_publishing_queue()
        second = app.prepare_publishing_queue()
        self.assertEqual(first, {"market_brief": 1, "major_news": 1})
        self.assertEqual(second, {"market_brief": 0, "major_news": 0})
        statuses = {row["content_type"]: row["status"]
                    for row in app.rows("SELECT content_type,status FROM publishing_queue")}
        self.assertEqual(statuses["market_brief"], "awaiting_media_and_account_setup")
        self.assertEqual(statuses["major_news"], "needs_editor_review")

    def test_publisher_does_not_queue_stale_market_prices(self):
        db = app.db_connect()
        db.execute("""INSERT INTO crypto_market(symbol,base,quote,last_price,price_change_percent_24h,
                      high_price_24h,low_price_24h,base_volume_24h,quote_volume_24h,observed_at,
                      provider,source_url,fetched_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   ("BTCUSDT","BTC","USDT",91000.0,2.1,92000.0,89000.0,1200.0,109200000.0,
                    "2026-12-01T09:00:00+00:00","Binance Spot public market data",
                    "https://data-api.binance.vision/api/v3/ticker/24hr","2026-12-01T09:00:00+00:00"))
        db.execute("""INSERT INTO fx_rates(base,quote,rate,rate_date,provider,source_url,data_type,fetched_at)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   ("USD","KWD",0.306,"2026-11-20","Test FX","https://example.com/fx",
                    "reference","2026-11-20T09:00:00+00:00"))
        db.commit()
        db.close()
        result = app.prepare_publishing_queue()
        self.assertEqual(result["market_brief"], 0)
        self.assertEqual(app.rows("SELECT id FROM publishing_queue"), [])

    def test_dashboard_shows_crypto_and_social_queue_panels(self):
        page = app.page()
        self.assertIn("Crypto spot snapshot", page)
        self.assertIn("Social publishing queue", page)
        self.assertIn("publishing is disabled", page.lower())


if __name__ == "__main__":
    unittest.main()
