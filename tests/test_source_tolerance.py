import subprocess
import sys
import unittest
from pathlib import Path


class ToleranceTest(unittest.TestCase):
    def test_invalid_tolerance_cannot_hide_disagreements(self):
        root = Path(__file__).resolve().parents[1]
        prices = root / "examples/synthetic_prices.csv"
        for value in ("nan", "inf", "-1", "0"):
            with self.subTest(value=value):
                result = subprocess.run(
                    [sys.executable, root / "scripts/desk.py", "check-data", prices,
                     "--second", prices, "--tolerance-pct", value],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0 if value == "0" else 2)
                if value != "0":
                    self.assertIn("--tolerance-pct", result.stderr)
                    self.assertEqual(result.stdout, "")
