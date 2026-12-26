"""Model-independent tests for caching, term readings and cue timing."""
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import RATE, read_script, cached_audio
from narrate import download, master, GENERATOR


class NarrationTests(unittest.TestCase):
    def test_model_digest_required(self):
        with tempfile.TemporaryDirectory() as folder, patch("narrate.BUILD", Path(folder)):
            path = Path(folder) / "models"
            path.mkdir()
            (path / GENERATOR[1]).write_bytes(b"incomplete")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                download(*GENERATOR)

    def test_cache_rejects_changed_text_and_speed(self):
        import wave
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            row = read_script()[0]
            base = root / "voice" / row.key
            base.parent.mkdir()
            info = dict(speed=1., digest=row.digest)
            base.with_suffix(".json").write_text(json.dumps(info))
            with wave.open(str(base.with_suffix(".wav")), "wb") as f:
                f.setparams((1, 2, RATE, 0, "NONE", ""))
                f.writeframes(bytes(2*RATE))
            self.assertTrue(cached_audio(row, root, info))
            self.assertIsNone(cached_audio(row, root, dict(info, speed=1.1)))
            self.assertIsNone(cached_audio(replace(row, speech="変更後"), root))

    def test_board(self):
        rows = {r.key: r for r in read_script()}
        self.assertEqual(rows["03-15"].shots[1], ["detail", "glasses"])
        self.assertEqual(rows["11-13"].shots[1], ["detail", "envelope"])
        self.assertIn("クライアント、クレデンシャルズ", rows["07-10"].speech)
        self.assertIn("としてエドニーゴーゴーイチキュー", rows["14-02"].speech)
        self.assertIn("エスニーゴーロク", rows["09-06"].speech)
        self.assertIn("Ed25519", rows["14-02"].text)
        self.assertEqual([int(x[1][-1]) for x in rows["16-02"].shots], [0, 1, 2])
        for key, index, contact in [("13-12", 1, .776), ("15-10", 0, .594)]:
            pose = rows[key].shots[index]
            self.assertEqual(pose[1], "sign")
            self.assertEqual(pose[3][2][0], contact)

    def test_audio(self):
        try:
            import numpy as np
            import scipy.signal
        except ImportError:
            self.skipTest("音声処理テストには scipy が必要です")
        for x in (np.zeros(44100), np.full(44100, np.nan)):
            with self.assertRaises(ValueError):
                master(x, 44100)
        x = master(np.sin(2*np.pi*320*np.arange(44100)/44100), 44100)
        self.assertEqual(x.dtype, np.int16)
        self.assertTrue(np.all(x[:960] == 0) and np.all(x[-1680:] == 0))
        self.assertTrue(1000 < abs(x).max() < .6*32768)
