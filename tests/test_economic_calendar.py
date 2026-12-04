import unittest

import economic_calendar


SAMPLE_ICS = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:bls-cpi-20261210@example.test
DTSTAMP:20261201T120000Z
DTSTART;TZID=America/New_York:20261210T083000
SUMMARY:Consumer Price Index
DESCRIPTION:CPI release\\nOfficial publication
END:VEVENT
BEGIN:VEVENT
UID:bls-other-20261211@example.test
DTSTART:20261211T150000Z
SUMMARY:Regional economic report
STATUS:CANCELLED
END:VEVENT
END:VCALENDAR
"""


class CalendarParserTests(unittest.TestCase):
    def test_parses_local_tz_and_utc_events(self):
        events = economic_calendar.parse_ics(SAMPLE_ICS)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["uid"], "bls-cpi-20261210@example.test")
        self.assertEqual(events[0]["timezone"], "America/New_York")
        self.assertTrue(events[0]["start_utc"].endswith("+00:00"))
        self.assertEqual(events[0]["classification"], "PFEI")
        self.assertEqual(events[0]["status"], "CONFIRMED")
        self.assertIn("Official publication", events[0]["description"])

        self.assertEqual(events[1]["timezone"], "UTC")
        self.assertEqual(events[1]["classification"], "Other BLS release")
        self.assertEqual(events[1]["status"], "CANCELLED")

    def test_supports_date_only_events_and_folded_lines(self):
        text = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:holiday-1
DTSTART;VALUE=DATE:20261225
SUMMARY:Christmas Day
  - Federal holiday
END:VEVENT
END:VCALENDAR
"""
        events = economic_calendar.parse_ics(text)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["summary"], "Christmas Day - Federal holiday")

    def test_eastern_daylight_and_standard_offsets(self):
        text = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:summer
DTSTART;TZID=America/New_York:20260710T083000
SUMMARY:Summer release
END:VEVENT
BEGIN:VEVENT
UID:winter
DTSTART;TZID=America/New_York:20261210T083000
SUMMARY:Winter release
END:VEVENT
END:VCALENDAR
"""
        events = economic_calendar.parse_ics(text)
        self.assertTrue(events[0]["start_local"].endswith("-04:00"))
        self.assertEqual(events[0]["start_utc"], "2026-07-10T12:30:00+00:00")
        self.assertTrue(events[1]["start_local"].endswith("-05:00"))
        self.assertEqual(events[1]["start_utc"], "2026-12-10T13:30:00+00:00")

    def test_classifies_holidays_separately(self):
        text = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:holiday
DTSTART;VALUE=DATE:20261225
SUMMARY:Christmas Day Holiday
END:VEVENT
END:VCALENDAR
"""
        events = economic_calendar.parse_ics(text)
        self.assertEqual(events[0]["classification"], "Holiday")

    def test_ignores_incomplete_events(self):
        text = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:missing-start
SUMMARY:Incomplete
END:VEVENT
END:VCALENDAR
"""
        self.assertEqual(economic_calendar.parse_ics(text), [])


if __name__ == "__main__":
    unittest.main()
