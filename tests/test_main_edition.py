"""本編の章構成と、特に絵だけで誤解されやすい場面を検査する。"""
import json
import unittest

from tools.common import ROOT, read_script


class MainEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {line.key: line for line in read_script()}

    def test_standalone_lesson(self):
        for row in self.rows.values():
            content = row.title + row.text + str(row.shots)
            self.assertNotRegex(content, r"別動画|別の動画|発展編|リプレイ攻撃|レコード番号|Ed25519|歩数|0-RTT")
        self.assertIn("秘密鍵", self.rows["13-15"].text)
        self.assertIn("拾った人", self.rows["14-01"].text)
        self.assertEqual(self.rows["16-06"].shots, [["ending"]])

    def test_drawings(self):
        self.assertEqual(self.rows["08-05"].shots[0][2], "unsafe")
        self.assertEqual([op[2] for op in self.rows["08-06"].shots], ["wallet", "signin"])
        for key in ("12-03", "12-04"):
            self.assertIn("17B", str(self.rows[key].shots))
        self.assertEqual(self.rows["12-14"].shots, [["rules"]])
        self.assertEqual(self.rows["06-23"].shots[0], ["destination", False])
        self.assertEqual(self.rows["06-25"].shots[0], ["destination", True])
        self.assertIn("pair:", str(self.rows["09-14"].shots))
        self.assertEqual(self.rows["14-04"].shots, [["keys", 3]])
        self.assertEqual(self.rows["15-04"].shots, [["compareHash"]])

    def test_highlights_belong_to_script(self):
        terms = json.loads((ROOT / "studio/terms.json").read_text(encoding="utf-8"))
        for key, words in terms.items():
            for word in words:
                self.assertEqual(self.rows[key].text.count(word), 1, (key, word))
