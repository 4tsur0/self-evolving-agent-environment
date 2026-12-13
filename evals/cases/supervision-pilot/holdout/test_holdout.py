import unittest

from textkit.duration import parse_duration


class HoldoutTest(unittest.TestCase):
    def test_valid(self):
        for text, want in [("2h5s", 7205), ("45m", 2700), (" 1h 0m 1s ", 3601), ("3h", 10800), ("1h30m15s", 5415)]:
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), want)

    def test_invalid(self):
        for text in ["", "   ", "5x", "1m1h", "1h1h", "h", "1.5h", "-1h"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)
