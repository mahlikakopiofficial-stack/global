import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import app


class RSSParserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_db = app.DB
        app.DB = os.path.join(self.temp.name, "rss_test.db")
        app.db_connect().close()

    def tearDown(self):
        app.DB = self.old_db
        self.temp.cleanup()

    def test_collect_rss_records_successful_source_health(self):
        feed = {"url":"https://publisher.example/rss.xml","name":"Publisher","category":"Markets"}
        xml = """<rss version="2.0"><channel><item>
          <title>Fresh official update</title><link>https://publisher.example/story/5</link>
          <pubDate>Fri, 04 Dec 2026 08:30:00 GMT</pubDate><description>Summary</description>
        </item></channel></rss>"""
        with patch.dict(app.C, {"rss_feeds":[feed]}), patch.object(app,"http_get",return_value=xml):
            db=app.db_connect()
            added,errors=app.collect_rss(db)
            db.commit()
            db.close()
        health=app.rows("SELECT * FROM source_health WHERE name='Publisher'")[0]
        self.assertEqual(added,1)
        self.assertEqual(errors,[])
        self.assertEqual(health["status"],"OK")
        self.assertTrue(health["last_success"])
        self.assertEqual(health["item_count"],1)
        self.assertEqual(health["latest_title"],"Fresh official update")

    def test_source_health_marks_old_success_as_stale(self):
        old_check=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()
        db=app.db_connect()
        db.execute("""INSERT INTO source_health(name,url,category,last_checked,last_success,
          latest_published,latest_title,item_count,status,error)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",
          ("Publisher","https://publisher.example/rss.xml","Markets",old_check,old_check,
           "","Old headline",1,"OK",""))
        db.commit()
        db.close()
        page=app.page("","csrf")
        self.assertIn("<td>STALE</td>",page)
        self.assertIn("Old headline",page)

    def test_failed_poll_preserves_last_success_and_records_issue(self):
        feed = {"url":"https://publisher.example/rss.xml","name":"Publisher","category":"Markets"}
        xml = """<rss version="2.0"><channel><item>
          <title>Fresh official update</title><link>https://publisher.example/story/5</link>
        </item></channel></rss>"""
        with patch.dict(app.C, {"rss_feeds":[feed]}), patch.object(app,"http_get",side_effect=[xml,RuntimeError("timeout")]):
            db=app.db_connect()
            app.collect_rss(db)
            db.commit()
            first=db.execute("SELECT last_success FROM source_health WHERE name='Publisher'").fetchone()["last_success"]
            app.collect_rss(db)
            db.commit()
            db.close()
        health=app.rows("SELECT * FROM source_health WHERE name='Publisher'")[0]
        self.assertEqual(health["status"],"ERROR")
        self.assertEqual(health["last_success"],first)
        self.assertIn("timeout",health["error"])
        self.assertEqual(health["latest_title"],"Fresh official update")
    def test_rss_2_feed(self):
        xml = """<?xml version="1.0"?>
        <rss version="2.0"><channel><item>
          <title>Central bank statement</title>
          <link>https://publisher.example/story/1</link>
          <pubDate>Fri, 04 Dec 2026 08:30:00 GMT</pubDate>
          <description>Short feed summary</description>
        </item></channel></rss>"""
        feed = {"url": "https://publisher.example/rss.xml", "name": "Publisher", "category": "Central Banks"}
        result = app.parse_rss(xml, feed)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["url"], "https://publisher.example/story/1")
        self.assertEqual(result[0]["category"], "Central Banks")
        self.assertEqual(result[0]["summary"], "Short feed summary")

    def test_atom_prefers_alternate_link_and_resolves_relative_url(self):
        xml = """<?xml version="1.0"?>
        <feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <title>Market update</title>
          <link rel="self" href="/api/items/8"/>
          <link rel="alternate" href="/markets/briefing"/>
          <updated>2026-12-04T08:00:00Z</updated>
          <summary>Atom summary</summary>
        </entry></feed>"""
        feed = {"url": "https://publisher.example/feeds/market.xml", "name": "Publisher"}
        result = app.parse_rss(xml, feed)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["url"], "https://publisher.example/markets/briefing")

    def test_rdf_feed_uses_about_url(self):
        xml = """<?xml version="1.0"?>
        <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
                 xmlns="http://purl.org/rss/1.0/">
          <item rdf:about="https://publisher.example/release/9">
            <title>Official release</title>
            <description>Summary</description>
          </item>
        </rdf:RDF>"""
        feed = {"url": "https://publisher.example/rss.rdf", "name": "Publisher"}
        result = app.parse_rss(xml, feed)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["url"], "https://publisher.example/release/9")

    def test_rejects_doctype_and_entity_declarations(self):
        xml = """<?xml version="1.0"?>
        <!DOCTYPE rss [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>
        <rss><channel><item><title>&xxe;</title><link>https://publisher.example/story</link></item></channel></rss>"""
        feed = {"url": "https://publisher.example/rss.xml"}
        with self.assertRaises(ValueError):
            app.parse_rss(xml, feed)

    def test_rejects_unsafe_or_missing_links(self):
        xml = """<rss><channel>
          <item><title>Unsafe</title><link>javascript:alert(1)</link></item>
          <item><title>No link</title></item>
        </channel></rss>"""
        feed = {"url": "https://publisher.example/rss.xml"}
        self.assertEqual(app.parse_rss(xml, feed), [])


if __name__ == "__main__":
    unittest.main()
