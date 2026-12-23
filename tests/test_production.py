"""音声エンジンや動画ファイルがなくても実行できる回帰テスト。"""

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build import plan, timestamp
from common import RATE, ROOT, SAMPLES_PER_FRAME, read_script


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = read_script()

    def test_script(self):
        self.assertEqual({line.chapter for line in self.lines}, set(range(1, 17)))
        self.assertEqual(len({line.key for line in self.lines}), len(self.lines))
        self.assertTrue(any("OAuth 2.0" in line.text for line in self.lines))
        self.assertTrue(any("ピクシー" in line.speech for line in self.lines))
        for line in self.lines:
            self.assertNotRegex(line.speech, "[A-Za-z]", line.key)

    def test_art(self):
        used = {"tokens", "links", "cast"}
        for line in self.lines:
            for op in line.shots:
                if op[0] == "acting":
                    used.add(op[1])
                    self.assertEqual(op[-1][0][0], 0)
                    self.assertEqual(op[-1], sorted(op[-1]))
                elif op[0] in ("panel", "folio", "displayPhone", "laptop", "twin"):
                    for key in op[1:3 if op[0] == "twin" else 2]:
                        self.assertRegex(key, r"^[a-z]+[0-3]$")
                        used.add(key[:-1])
        self.assertEqual(used, {p.stem for p in (ROOT / "assets").glob("*.webp")})
        for name in used:
            with (ROOT / "assets" / (name + ".webp")).open("rb") as f:
                self.assertEqual(f.read(12)[8:], b"WEBP")

    def test_complete_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = plan(self.lines, out, preview=True)
            pos = 0
            for cut in data["cuts"]:
                self.assertEqual(pos, cut["start"])
                self.assertGreater(cut["frames"], 0)
                pos += cut["frames"]
            self.assertEqual(data["frames"], pos)
            self.assertEqual((out / "chapters.txt").read_text(encoding="utf-8").count("[CHAPTER]"), 16)
            srt = (out / "subtitles.srt").read_text(encoding="utf-8")
            self.assertEqual(srt.count(" --> "), len(self.lines))
            self.assertIn(timestamp(pos), srt)
            self.assertFalse((out / "narration.wav").exists())

    def test_frame_padding_and_missing_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice").mkdir()
            lines = self.lines[:3]
            with self.assertRaisesRegex(ValueError, lines[0].key):
                plan(lines, root / "all", build=root)
            for i, line in enumerate(lines):
                dest = root / "voice" / line.key
                with wave.open(str(dest.with_suffix(".wav")), "wb") as f:
                    f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    f.writeframes(bytes(2 * (RATE + i)))
                dest.with_suffix(".json").write_text(json.dumps({"digest": line.digest}), encoding="utf-8")
            data = plan(lines, root / "all", build=root)
            self.assertEqual(data["frames"], 24 + 3 + 25 + 3 + 25 + 24)
            with wave.open(str(root / "all/narration.wav"), "rb") as f:
                self.assertEqual(f.getnframes(), data["frames"] * SAMPLES_PER_FRAME)


if __name__ == "__main__":
    unittest.main()
