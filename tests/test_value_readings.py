"""字幕を維持し、独立した「値」の誤読を防ぐ。"""
import unittest

from tools.common import read_script


class ValueReadingsTest(unittest.TestCase):
    def test_values_and_compounds(self):
        rows = {row.key: row for row in read_script()}
        for key, phrase in {
            "03-21": "公開値",
            "04-07": "変わるあたい",
            "04-08": "同じあたい",
            "04-10": "はちばんのあたい",
            "15-06": "含まれるあたい",
        }.items():
            with self.subTest(key=key):
                self.assertIn("値", rows[key].text)
                self.assertIn(phrase, rows[key].speech)
        self.assertIn("ハッシュ値", rows["15-06"].speech)
