import os
import sqlite3
import tempfile
import unittest

import app


class AppCoreTests(unittest.TestCase):
    def test_safe_http_url(self):
        self.assertTrue(app.safe_http_url("https://example.com/story"))
        self.assertTrue(app.safe_http_url("http://example.com"))
        self.assertFalse(app.safe_http_url("javascript:alert(1)"))
        self.assertFalse(app.safe_http_url("file:///etc/passwd"))
        self.assertFalse(app.safe_http_url("https://user:pass@example.com"))

    def test_save_article_deduplicates(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            path = f.name
        try:
            db = sqlite3.connect(path)
            db.execute("""CREATE TABLE articles(
                id INTEGER PRIMARY KEY, url TEXT UNIQUE NOT NULL, title TEXT NOT NULL,
                source TEXT, published TEXT, category TEXT, collected TEXT NOT NULL,
                summary TEXT DEFAULT '')""")
            self.assertEqual(app.save_article(db, "https://example.com/a", "Headline", "Example", "", "Stocks"), 1)
            self.assertEqual(app.save_article(db, "https://example.com/a", "Headline", "Example", "", "Stocks"), 0)
            db.close()
        finally:
            os.unlink(path)

    def test_draft_is_a_template_and_has_disclaimer(self):
        article = {"title": "Central bank update", "source": "Example publisher",
                   "url": "https://example.com/story", "category": "Central Banks"}
        body = app.make_draft(article)
        self.assertIn("What happened:", body)
        self.assertIn("verify", body.lower())
        self.assertIn("Not investment advice", body)
        self.assertIn("https://example.com/story", body)


if __name__ == "__main__":
    unittest.main()
