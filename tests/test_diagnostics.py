"""Unit tests for L1 diagnostic helpers (ping and offline subnet analysis)."""

import subprocess
import unittest
from unittest.mock import MagicMock, patch

from src.diagnostics import analyze_subnet, ping_host


class DiagnosticsTests(unittest.TestCase):
    @patch("src.diagnostics.platform.system", return_value="Linux")
    @patch("src.diagnostics.subprocess.run")
    def test_ping_reachable_linux(self, mock_run, _mock_sys):
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "rtt min/avg/max/mdev = 10.2/12.5/15.0/1.2 ms"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        res = ping_host("8.8.8.8")
        self.assertTrue(res["ok"])
        self.assertTrue(res["reachable"])
        self.assertEqual(res["avg_ms"], "12.5 ms")

    @patch("src.diagnostics.platform.system", return_value="Windows")
    @patch("src.diagnostics.subprocess.run")
    def test_ping_reachable_windows(self, mock_run, _mock_sys):
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "Minimum = 9ms, Maximum = 14ms, Average = 11ms"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        res = ping_host("1.1.1.1")
        self.assertTrue(res["ok"])
        self.assertTrue(res["reachable"])
        self.assertEqual(res["avg_ms"], "11 ms")

    @patch("src.diagnostics.subprocess.run", side_effect=subprocess.TimeoutExpired("ping", 5))
    def test_ping_timeout(self, _mock_run):
        res = ping_host("10.255.255.1")
        self.assertTrue(res["ok"])
        self.assertFalse(res["reachable"])
        self.assertIsNone(res["avg_ms"])

    def test_ping_rejects_invalid_host(self):
        res = ping_host("8.8.8.8 && whoami")
        self.assertFalse(res["ok"])

    def test_analyze_ipv4_subnet(self):
        res = analyze_subnet("192.168.10.5/26")
        self.assertTrue(res["ok"])
        self.assertEqual(res["version"], "IPv4")
        self.assertEqual(res["network"], "192.168.10.0")
        self.assertEqual(res["netmask"], "255.255.255.192")
        self.assertEqual(res["broadcast"], "192.168.10.63")
        self.assertEqual(res["usable_hosts"], 62)

    def test_analyze_invalid_subnet(self):
        res = analyze_subnet("999.999.0.0/24")
        self.assertFalse(res["ok"])


if __name__ == "__main__":
    unittest.main()
