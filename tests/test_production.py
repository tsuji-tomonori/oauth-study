"""音声エンジンや動画ファイルがなくても実行できる回帰テスト。"""

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build import plan, timestamp
from check_video import verify
from common import RATE, ROOT, SAMPLES_PER_FRAME, read_script


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = read_script()
        cls.counters = json.loads((ROOT / "src/counters.json").read_text(encoding="utf-8"))

    def test_script(self):
        self.assertEqual({line.chapter for line in self.lines}, set(range(1, 17)))
        self.assertEqual(len({line.key for line in self.lines}), len(self.lines))
        self.assertTrue(any("OAuth 2.0" in line.text for line in self.lines))
        self.assertTrue(any("ピクシー" in line.speech for line in self.lines))
        for line in self.lines:
            self.assertNotRegex(line.speech, "[A-Za-z]", line.key)

    def test_technical_readings(self):
        by_id = {row.key: row for row in self.lines}
        for key, original, spoken in [
            ("03-21", "公開値", "コウカイチ"),
            ("04-07", "変わる値", "変わるアタイ"),
            ("04-08", "同じ値", "同じアタイ"),
            ("04-09", "8番", "ハチバン"),
            ("04-10", "8番の値", "ハチバンのアタイ"),
            ("06-22", "36斤", "サンジュウロッキン"),
            ("06-25", "8斤", "ハッキン"),
            ("15-06", "ハッシュ値", "ハッシュチ"),
            ("15-06", "含まれる値", "含まれるアタイ"),
        ]:
            self.assertIn(original, by_id[key].text)
            self.assertIn(spoken, by_id[key].speech)

    def test_art(self):
        used = {"tokens", "links", "cast"}
        for line in self.lines:
            for op in line.shots:
                if op[0] == "counter":
                    frames = self.counters[op[1]][op[2]]
                    self.assertIsInstance(frames, list)
                    self.assertTrue(frames)
                    for key in frames:
                        self.assertRegex(key, r"^[a-z]+[0-3]$")
                        used.add(key[:-1])
                elif op[0] == "counterPair":
                    used.add("robot")
                    self.assertIn(op[1], ("orders", "inventory", "both"))
                elif op[0] == "acting":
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

    def test_counter_visits_and_token_destinations(self):
        # 認可サーバーで発券し、それぞれの API で対応する券を提示する。
        by_id = {row.key: row for row in self.lines}
        for line, role in [("06-04", "orders"), ("06-07", "inventory")]:
            shots = by_id[line].shots
            self.assertEqual(shots[0][:2], ["counterPair", role])
            self.assertEqual(shots[1][:3], ["counter", role, "direct"])
        for line, role, count in [
            ("06-06", "orders", 36), ("06-08", "inventory", 8),
            ("06-22", "orders", 36), ("06-25", "inventory", 8),
            ("07-08", "orders", 36),
        ]:
            row = by_id[line]
            self.assertIn(f"{count}斤", row.text)
            reply = row.shots[-1]
            self.assertEqual(reply[:2], ["counter", role])
            self.assertIn(reply[2], ("result", "reply"))
            self.assertEqual(reply[4], f"{count} 斤")
        for issue, present, role, label in [
            ("06-16", "06-22", "orders", "注文用の利用券"),
            ("06-24", "06-25", "inventory", "在庫用の利用券"),
            ("07-06", "07-07", "orders", "注文用の利用券"),
        ]:
            grant = next(op for op in by_id[issue].shots if op[:3] == ["counter", "authorization", "issue"])
            self.assertEqual(grant[3:5], ["pass", label])
            self.assertEqual(by_id[present].shots[0][:5], ["counter", role, "present", "pass", label])
        self.assertEqual(self.counters["authorization"]["apply"], ["robot0"])
        self.assertEqual(self.counters["orders"]["present"], ["workbot3"])
        self.assertEqual(self.counters["inventory"]["present"], ["slip3"])
        for phase in ("direct", "result", "present", "reply"):
            self.assertTrue(set(self.counters["orders"][phase]).isdisjoint(self.counters["inventory"][phase]))

    def test_video_validation_rejects_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = plan(self.lines[:1], out, preview=True)
            srt = (out / "subtitles.srt").read_text(encoding="utf-8")
            duration = data["frames"] / data["fps"]
            video = dict(codec_type="video", codec_name="h264", width=1280, height=720,
                         r_frame_rate="24/1", nb_frames=data["frames"], duration=duration)
            audio = dict(codec_type="audio", codec_name="aac", duration=duration)
            chapter = dict(start_time=0, end_time=duration, tags={"title": self.lines[0].title})
            media = {"streams": [video, audio], "chapters": [chapter]}
            verify(data, media, srt)
            with self.assertRaisesRegex(ValueError, "字幕"):
                verify(data, media, srt.replace("00:00:00,000", "00:00:00,300"))
            audio["duration"] = duration + 0.1
            with self.assertRaisesRegex(ValueError, "audio"):
                verify(data, media, srt)
            audio["duration"] = duration
            chapter["start_time"] = 1
            with self.assertRaisesRegex(ValueError, "章の位置"):
                verify(data, media, srt)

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
