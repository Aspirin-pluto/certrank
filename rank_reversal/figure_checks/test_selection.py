"""Exercise the Figure 1 checker in a small, disposable copy of its inputs."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        paths = [
            'figure_checks/selection.py', 'SHA256SUMS', 'audit/trace291.json',
            'results/fixed_72.csv', 'data/raw/sc2026/scores.csv', 'docs/selection.svg',
            'plots/framework.svg', 'framework_src/flow.json', 'framework_src/framework_paths.svg',
        ]
        for ext in ('.tex', '.pdf'):
            paths.extend(p.relative_to(ROOT) for p in (ROOT / 'plots').glob('*' + ext))
        for name in paths:
            dest = cls.root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, dest)

    def check(self):
        return subprocess.run([sys.executable, '-B', 'figure_checks/selection.py'],
                              cwd=self.root, capture_output=True, text=True)

    def test_intact(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_file(self):
        for name in ('plots/selection.tex', 'plots/selection.pdf', 'audit/trace291.json'):
            with self.subTest(name=name):
                path = self.root / name
                saved = path.rename(path.with_suffix('.saved'))
                try:
                    result = self.check()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(path.name, result.stderr)
                finally:
                    saved.rename(path)

    def test_wrong_rank(self):
        path = self.root / 'audit/trace291.json'
        original = path.read_bytes()
        trace = json.loads(original)
        trace['records'][0]['ranks'][0][0] -= 1
        try:
            path.write_text(json.dumps(trace))
            result = self.check()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('hidden ranks', result.stderr)
        finally:
            path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
