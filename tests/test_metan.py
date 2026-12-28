"""実エンジンを使わずに、読み分け・間・強調・画面の切り替えを検査する。"""

import shutil
import sys
import tempfile
import unittest
from array import array
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import common
from build import shot_starts
from common import Phrase, SOURCE, read_script
from metan import Span, balance, direct, shape


class DeliveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {line.key: line for line in read_script()}

    def test_readings_in_context(self):
        for key, fragment in {
            "03-06": "ついになる秘密鍵",
            "03-13": "オレンジいろ",
            "03-18": "きいろと、赤と、青が",
            "04-05": "送るガワと受け取るガワが",
            "04-06": "次はナナバン",
            "04-09": "ハチバンです。",
            "04-10": "受け取るガワは、ハチバンのあたい",
            "06-01": "利用するガワを",
            "06-06": "予約はサンジュウロッキン",
            "06-17": "じゅっぷんかん",
            "06-29": "オー、オース、にてんゼロ",
            "09-06": "エスニーゴーロク",
            "09-17": "横取りに対して",
            "13-09": "受け取るガワは、対応する",
            "14-05": "数をゴーとします。",
            "14-13": "受け取ったガワは",
            "14-20": "署名の対象",
        }.items():
            with self.subTest(key=key):
                self.assertIn(fragment, self.rows[key].speech)
        for row in self.rows.values():
            self.assertEqual(row.speech.count("ガワ"), row.text.count("側"), row.key)
            self.assertEqual(row.speech.count("しるし"), row.text.count("印"), row.key)

    def test_breaths_and_contrasts(self):
        self.assertEqual(len(self.rows), 250)
        self.assertIn("買い物を、自動で", self.rows["01-01"].speech)
        self.assertNotIn("買い物を、", self.rows["01-01"].text)
        self.assertGreater(self.rows["01-04"].delivery[-1].pause_ms,
                           self.rows["01-01"].delivery[-1].pause_ms)
        for key, word in (("05-10", "ニンショオ"), ("05-11", "ニンカ")):
            self.assertEqual(self.rows[key].delivery[-1].focus, word)
        self.assertGreaterEqual(self.rows["16-04"].delivery[-1].pause_ms, 1000)
        self.assertGreaterEqual(self.rows["16-05"].delivery[1].pause_ms, 1000)

    def test_score_checks_text_and_does_not_change_other_voices(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            for name in ("storyboard.json", "narration.txt", "readings.json",
                         "metan-readings.json", "metan.tsv"):
                shutil.copy(SOURCE / name, source)
            path = source / "metan.tsv"
            path.write_text(path.read_text(encoding="utf-8").replace("買い物を", "買い物が", 1),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "01-01"):
                read_script(source)
            original = (SOURCE / "metan.tsv").read_text(encoding="utf-8")
            path.write_text(original.replace("\t-\n", "\tcut\n", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "切り替え位置"):
                read_script(source)
            with patch.object(common, "VOICE", "pocket"):
                self.assertTrue(all(not row.delivery and not row.cut_after for row in read_script(source)))

    def test_cuts_follow_pauses(self):
        row = self.rows["11-10"]
        info = {"phrases": [[2000, 26000], [36000, 60000], [72000, 86000], [103000, 166000]]}
        # 宛先と識別子の表示を、それぞれの句の手前の休止まで待つ。
        self.assertEqual(shot_starts(row, 170, info), [0, 67, 98])
        self.assertEqual(shot_starts(row, 170, {}), [0, 56, 113])
        with self.assertRaisesRegex(ValueError, "11-10"):
            shot_starts(row, 170, {"phrases": info["phrases"][:-1]})

    def test_inner_number_gaps_and_unvoiced_moras(self):
        def group(kana, pitch, last=False):
            mora = dict(text=kana, pitch=pitch, consonant_length=.05, vowel_length=.09)
            return dict(moras=[mora], pause_mora=None if last else dict(vowel_length=.5))

        parts = (Phrase("ご、ご、", 540, 650, .5, .6, "ゴゴ"),
                 Phrase("です。", 250, 460, -.5, -.2))
        row = replace(self.rows["14-02"], delivery=parts)
        groups = [group("ゴ", 5.5), group("ゴ", 5.4), group("ス", 0, True)]
        query = dict(accent_phrases=groups, prePhonemeLength=.1, speedScale=1)
        spans = direct(query, row)
        self.assertEqual(spans[0].focus, (spans[0].start, spans[0].end))
        self.assertLess(groups[0]["pause_mora"]["vowel_length"], .1)
        self.assertGreater(groups[1]["pause_mora"]["vowel_length"], .5)
        self.assertGreater(groups[0]["moras"][0]["pitch"], 5.5)
        self.assertEqual(groups[2]["moras"][0]["pitch"], 0)
        with self.assertRaisesRegex(ValueError, "区切り"):
            direct(dict(query, accent_phrases=groups[:1]), row)

    def test_gain_and_quiet_pauses(self):
        query = dict(postPhonemeLength=.15, speedScale=1)
        spans = [Span(2400, 12000, (4800, 9000)), Span(24000, 33600, None)]
        phrases = [Phrase("あ", 400, 500, 1, 0), Phrase("い", 400, 460, -1, 0)]
        data = array("h", [1800] * 37200)
        data[12000:24000] = array("h", [50] * 12000)
        pcm = data.tobytes()
        out = array("h", balance(pcm, query, spans, phrases))
        self.assertEqual(len(data), len(out))
        self.assertGreater(out[6500], out[3500])
        self.assertGreater(out[3500], out[26000])
        self.assertEqual((out[0], out[-1]), (0, 0))
        self.assertLess(abs(out[18000]), 15)
        self.assertGreater(out[11999], 1000)
        self.assertGreater(out[24000], 1000)
        with self.assertRaisesRegex(ValueError, "長さ"):
            balance(pcm[:2000], query, spans, phrases)
        with self.assertRaisesRegex(ValueError, "音声がありません"):
            balance(bytes(len(pcm)), query, spans, phrases)

    def test_weak_initial_consonants(self):
        for kana, consonant in (("ウェ", "w"), ("リ", "r")):
            with self.subTest(kana=kana):
                mora = dict(text=kana, consonant=consonant, consonant_length=.012,
                            vowel_length=.10, pitch=5.5)
                moras = [mora, mora.copy()]
                shape(moras, Phrase(kana * 2, 220, 460, 0, 0), 0)
                self.assertGreaterEqual(moras[0]["consonant_length"], .04)
                self.assertLess(moras[1]["consonant_length"], .02)
