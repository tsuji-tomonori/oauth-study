"""Check the delivered Sound cues against the actual script and 24 fps edits."""
import json
import shutil
import subprocess
import sys
import unittest

from tools.common import ROOT, read_script


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise unittest.SkipTest("FFmpeg is required for the soundtrack tests")
        sys.path.insert(0, str(ROOT / "studio"))
        try:
            import mix
        except ModuleNotFoundError as error:
            if error.name in {"numpy", "scipy", "PIL"}:
                raise unittest.SkipTest("Install studio/requirements.txt to test audio") from error
            raise
        finally:
            sys.path.pop(0)
        cls.mix = mix

    def test_assets(self):
        cues = ROOT / "studio" / "cues"
        names = [name for name, _ in self.mix.CUES.values()]
        self.assertCountEqual(names, [f.stem for f in cues.glob("c*.flac")])
        for name in names:
            with self.subTest(cue=name):
                data = subprocess.check_output([
                    "ffprobe", "-v", "error", "-of", "json", "-show_streams",
                    str(cues / (name + ".flac")),
                ])
                track, = json.loads(data)["streams"]
                self.assertEqual(track["codec_name"], "flac")
                self.assertEqual(int(track["sample_rate"]), self.mix.SR)
                self.assertEqual(track["channels"], 2)
                self.assertGreater(float(track["duration"]), 0)

    def test_all_chapters_and_individual_renders(self):
        changes = {"03-11": "c03b", "03-21": "c03c", "06-13": "c06b"}
        for chapter in range(17):
            rows = {}
            frame = 0
            expect = []
            for line in read_script():
                if chapter and line.chapter != chapter:
                    continue
                if line.number == 1 or line.key in changes:
                    name = changes.get(line.key, f"c{line.chapter:02}")
                    if line.key in ("03-01", "06-01"):
                        name += "a"
                    expect.append((name, frame * 2000))
                end = frame + 102 + line.number
                rows[line.key] = {"i": frame, "j": end}
                frame = end
            with self.subTest(chapter=chapter):
                ranges = list(self.mix.cue_ranges(rows))
                self.assertEqual([(name, a) for name, a, _, _ in ranges], expect)
                self.assertEqual([b for _, _, b, _ in ranges],
                                 [a for _, a in expect[1:]] + [frame * 2000])

    def test_tempo_preserves_the_last_phrase_and_stereo(self):
        import numpy as np
        sr = self.mix.SR
        # Two calibration tones mark the first and last parts of a cue.
        source = np.zeros((sr * 4, 2), dtype="f")
        signal = np.sin(2 * np.pi * 400 * np.arange(sr) / sr)
        source[:sr, 0] = signal
        source[-sr:, 1] = signal
        for frames in (40, 88, 96, 97, 115, 202):
            with self.subTest(frames=frames):
                n = frames * 2000
                audio = self.mix.retime(source, n)
                self.assertEqual(audio.shape, (n, 2))
                for ch, part in enumerate((audio[:n // 4], audio[-n // 4:])):
                    self.assertGreater(np.max(np.abs(part[:, ch])), .5)
                    power = np.abs(np.fft.rfft(part[:, ch]))
                    self.assertAlmostEqual(power.argmax() * sr / len(part), 400, delta=3)

    def test_short_preview_does_not_rush_the_entire_score(self):
        import numpy as np
        cue = np.ones((10 * self.mix.SR, 2), dtype="f")
        cue[self.mix.SR:] = 0
        np.testing.assert_array_equal(self.mix.retime(cue, self.mix.SR), cue[:self.mix.SR])


if __name__ == "__main__":
    unittest.main()
