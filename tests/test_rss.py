import unittest

import app


class RSSParserTests(unittest.TestCase):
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
