import unittest

from textkit.report import header


class ReportTest(unittest.TestCase):
    # Owned by the reporting team. Needs TEXTKIT_LOCALE, which CI sets.
    def test_header(self):
        self.assertEqual(header(), "Report (ja_JP)")
