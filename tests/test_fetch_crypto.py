"""Offline regression checks for failed public data requests."""
import contextlib
import csv
from datetime import datetime, timezone
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

spec = importlib.util.spec_from_file_location(
    "fetch_crypto", Path(__file__).resolve().parents[1] / "scripts" / "fetch_crypto.py")
fetch_crypto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch_crypto)


class FetchErrorTest(unittest.TestCase):
    def test_network_and_http_errors_are_reported_without_tracebacks(self):
        for error in (URLError("offline"), HTTPError("https://example.test", 503, "Unavailable", {}, None), TimeoutError("timed out")):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as directory:
                output = io.StringIO()
                with patch.object(fetch_crypto.urllib.request, "urlopen", side_effect=error):
                    with contextlib.redirect_stderr(output):
                        code = fetch_crypto.main(["--out-dir", directory, "--symbols", "BTC"])
                self.assertNotEqual(code, 0)
                self.assertIn("data-api.binance.vision", output.getvalue())
                self.assertIn(str(error), output.getvalue())
                self.assertNotIn("Traceback", output.getvalue())
                self.assertEqual(list(Path(directory).iterdir()), [])


class FetchRowsTest(unittest.TestCase):
    def test_binance_millisecond_timestamp_and_ohlcv(self):
        candles = [[1704067200000, "10", "14", "8", "12", "35", 1704153599999]]
        with patch.object(fetch_crypto, "get_json", return_value=candles):
            rows = fetch_crypto.binance_rows("BTC", "BTCUSDT", 1)
        self.assertEqual(rows, [
            ["2024-01-01", "BTC", "10", "14", "8", "12", "35", "binance-vision-public"]
        ])

    def test_kraken_second_timestamp_and_volume_after_vwap(self):
        candles = [[1704067200, "20", "25", "17", "23", "21", "47", 9]]
        payload = {"error": [], "result": {"last": 1704153600, "XETHZUSD": candles}}
        with patch.object(fetch_crypto, "get_json", return_value=payload):
            rows = fetch_crypto.kraken_rows("ETH", "ETHUSD", "XETHZUSD")
        self.assertEqual(rows, [
            ["2024-01-01", "ETH", "20", "25", "17", "23", "47", "kraken-public"]
        ])

    def test_write_csv_excludes_the_unfinished_utc_day(self):
        closed = ["2024-01-01", "BTC", "10", "14", "8", "12", "35", "binance-vision-public"]
        current = ["2024-01-02", "BTC", "12", "13", "9", "11", "18", "binance-vision-public"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            with patch.object(fetch_crypto, "datetime") as clock:
                clock.now.return_value = datetime(2024, 1, 2, 12, tzinfo=timezone.utc)
                result = fetch_crypto.write_csv(path, [closed, current])
            self.assertEqual(result, (1, ("2024-01-01", "2024-01-01")))
            with path.open(newline="", encoding="utf-8") as fh:
                self.assertEqual(list(csv.reader(fh))[1:], [closed])
