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
