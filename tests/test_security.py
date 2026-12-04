import unittest
from email.message import Message

import app


class LocalRequestSecurityTests(unittest.TestCase):
    def make_handler(self, host="127.0.0.1:8765", origin="http://127.0.0.1:8765", cookie="mahlika_csrf=test-token"):
        handler = object.__new__(app.Handler)
        handler.headers = Message()
        handler.headers["Host"] = host
        handler.headers["Origin"] = origin
        handler.headers["Cookie"] = cookie
        return handler

    def test_valid_local_csrf_submission(self):
        handler = self.make_handler()
        self.assertTrue(handler.csrf_valid({"csrf_token": "test-token"}))

    def test_rejects_missing_or_mismatched_token(self):
        handler = self.make_handler()
        self.assertFalse(handler.csrf_valid({}))
        self.assertFalse(handler.csrf_valid({"csrf_token": "wrong"}))

    def test_rejects_non_local_host(self):
        handler = self.make_handler(host="192.0.2.10:8765")
        self.assertFalse(handler.csrf_valid({"csrf_token": "test-token"}))

    def test_rejects_cross_origin_request(self):
        handler = self.make_handler(origin="http://127.0.0.1.attacker.invalid")
        self.assertFalse(handler.csrf_valid({"csrf_token": "test-token"}))


if __name__ == "__main__":
    unittest.main()
