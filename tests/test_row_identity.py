import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class RowIdentityTest(unittest.TestCase):
    def test_required_identity_fields_cannot_be_blank(self):
        script = Path(__file__).resolve().parents[1] / "scripts/desk.py"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            for symbol, source, field in [("", "demo", "symbol"), ("  ", "demo", "symbol"),
                                          ("ABC", "  ", "source")]:
                with self.subTest(field=field, symbol=symbol):
                    path.write_text("timestamp,symbol,open,high,low,close,volume,source\n"
                                    f"2025-01-01,{symbol},1,1,1,1,1,{source}\n", encoding="utf-8")
                    result = subprocess.run([sys.executable, script, "check-data", path],
                                            text=True, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    problems = json.loads(result.stdout)["blocked"][0]["problems"]
                    self.assertIn("missing " + field, problems)
