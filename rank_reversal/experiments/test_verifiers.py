"""Exercise the two standalone readers on intact and deliberately invalid witnesses."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StandaloneChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def copy(self, name):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
        return target

    def run_reader(self, script, success, *, optimized=False):
        flags = ['-O'] if optimized else []
        result = subprocess.run([sys.executable, '-I', '-B', *flags, script],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr or result.stdout[-200:])
        if optimized:
            self.assertIn('assertions', result.stderr)
        if not success:
            self.assertNotIn('Verified 72', result.stdout)
            self.assertNotIn('PASS both strict wins', result.stdout)

    def test_fixed_claims(self):
        script = self.copy('experiments/five.py')
        self.copy('data/raw/sc2025/main-ALL.tex')
        self.copy('data/raw/sc2026/scores.csv')
        table = self.copy('audit/fragmentation.csv')
        self.run_reader(script, True)
        with table.open(newline='') as src:
            rows = list(csv.DictReader(src))[:72]

        def write(batch):
            with table.open('w', newline='') as dst:
                writer = csv.DictWriter(dst, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(batch)

        write([dict(r, hidden_ids='', segments=0, exact=0) for r in rows])
        self.run_reader(script, False)
        self.run_reader(script, False, optimized=True)

        first = max(rows, key=lambda r: int(r['segments']))
        ids = first['hidden_ids']
        for change in (dict(hidden_ids=ids+' '+ids.split()[0]),
                       dict(A_count=99), dict(exact=int(first['exact']) + 1)):
            with self.subTest(change=change):
                write([dict(r, **change) if r is first else r for r in rows])
                self.run_reader(script, False)

    def test_disclosed_list(self):
        script = self.copy('example_291/read.py')
        cert = self.copy('example_291/certificate.json')
        self.run_reader(script, True)
        doc = json.loads(cert.read_text())
        shown = doc['list']
        for change in (dict(units='seconds'), dict(list=shown[:-1] + shown[:1]),
                       dict(list=[[*shown[0][:2], 60_000_000], *shown[1:]])):
            cert.write_text(json.dumps(dict(doc, **change)))
            self.run_reader(script, False)
        self.run_reader(script, False, optimized=True)


if __name__ == '__main__':
    unittest.main()
