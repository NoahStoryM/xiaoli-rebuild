import copy
import json
from pathlib import Path
import tempfile
import unittest
from demo import load_cue

class CueTests(unittest.TestCase):
    def read(self, cue):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"input.json"
            p.write_text(json.dumps(cue), encoding="utf-8")
            return load_cue(p)

    def setUp(self):
        self.cue = {"format":"rebuild-demo-cue/v1","fps":24,"frame_count":9,
                    "keys":[[0,0,0],[4,-.1,42],[8,0,0]]}

    def test_valid(self):
        out, sha = self.read(self.cue)
        self.assertEqual(out, self.cue)
        self.assertEqual(len(sha), 64)

    def test_bad_keys(self):
        for keys in ([[0,0,0],[4,0,0],[8,0,0]],
                     [[0,0,0],[4,0,20],[4,0,0]],
                     [[0,0,0],[4,.41,20],[8,0,0]],
                     [[0,0,0],[4,None,20],[8,0,0]],
                     [[0,0,0],[4,0,20],[8,1,0]]):
            cue = copy.deepcopy(self.cue)
            cue["keys"] = keys
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                self.read(cue)

if __name__ == "__main__":
    unittest.main()
