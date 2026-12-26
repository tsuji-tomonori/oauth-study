"""All narrators must share captions, not synthesis caches."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tools.common import ROOT
from tools.narrators import MODELS, credits


class NarratorTests(unittest.TestCase):
    def test_three_profiles(self):
        rows = []
        for name in MODELS:
            value = subprocess.check_output([sys.executable, '-c', '''
import json
from tools.common import read_script, CREDIT
rows = read_script()
print(json.dumps([CREDIT, [l.text for l in rows], [l.digest for l in rows]]))
'''], cwd=ROOT, env=dict(os.environ, OAUTH_VOICE=name), text=True)
            rows.append(json.loads(value))
            self.assertIn('ナレーション', credits(name))
        self.assertEqual(len({r[0] for r in rows}), 3)
        self.assertEqual(len({tuple(r[1]) for r in rows}), 1)
        for keys in zip(*(r[2] for r in rows), strict=True):
            self.assertEqual(len(set(keys)), 3)

    def test_sample(self):
        sys.path.insert(0, str(ROOT/'tools'))
        try:
            from audition import SAMPLE, read_script
            self.assertEqual(tuple(r.key for r in read_script() if r.key in SAMPLE), SAMPLE)
            self.assertEqual(len(SAMPLE), 6)
        finally:
            sys.path.pop(0)

class SpacingTests(unittest.TestCase):
    def test_breath_and_consonants(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('NumPy is installed in the audio environment')
        from tools.pause import shorten_gaps
        sound = np.ones(2400) * .1
        normal = np.r_[sound, np.zeros(12000), sound]
        np.testing.assert_array_equal(shorten_gaps(normal, 24000), normal)
        long_pause = np.r_[sound, np.zeros(36000), sound]
        result = shorten_gaps(long_pause, 24000)
        self.assertAlmostEqual(len(result)/24000, .83, places=2)
        np.testing.assert_array_equal(result[:2400], sound)
        np.testing.assert_array_equal(result[-2400:], sound)

class TechnicalReadingsTests(unittest.TestCase):
    def test_digits_and_mark(self):
        from unittest.mock import patch
        from tools import common
        for voice in MODELS:
            with patch.object(common, 'VOICE', voice):
                lines = {x.key: x for x in common.read_script()}
                self.assertIn('Ed25519', lines['14-02'].text)
                if voice == 'metan':
                    self.assertIn('に、ご、ご、いち、きゅう', lines['14-02'].speech)
                    continue
                self.assertIn('エスニーゴーロク', lines['09-06'].speech)
                self.assertIn('しるし', lines['09-06'].speech)
                self.assertIn('ゴーゴー' if voice=='pocket' else 'ごーごー', lines['14-02'].speech)
