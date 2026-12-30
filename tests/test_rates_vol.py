"""Unit tests for Interest Rate Cap, Floor & Swaption Pricer."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from rates_vol import (
    bachelier_option_price,
    black76_option_price,
    generate_rates_vol_memo,
    price_cap_floor,
    price_european_swaption,
    render_rates_vol_report_html,
)
from rates_vol.cli import main as cli_main


class TestRatesVol(unittest.TestCase):
    def test_black76_put_call_parity(self) -> None:
        call, _ = black76_option_price(0.045, 0.04, 2.0, 0.25, is_call=True)
        put, _ = black76_option_price(0.045, 0.04, 2.0, 0.25, is_call=False)
        self.assertAlmostEqual(call - put, 0.045 - 0.04, places=10)

    def test_bachelier_handles_negative_rates_and_parity(self) -> None:
        call, _ = bachelier_option_price(-0.005, 0.000, 1.5, 0.0075, is_call=True)
        put, _ = bachelier_option_price(-0.005, 0.000, 1.5, 0.0075, is_call=False)
        self.assertGreater(call, 0.0)
        self.assertAlmostEqual(call - put, -0.005 - 0.0, places=10)

    def test_cap_floor_parity_equals_swap_pv(self) -> None:
        fwds = [0.042, 0.043, 0.044, 0.045]
        cap = price_cap_floor(fwds, strike=0.040, volatility=0.22, kind="cap")
        flr = price_cap_floor(fwds, strike=0.040, volatility=0.22, kind="floor")
        swap_pv = sum(c.discount_factor * 0.25 * 10_000_000.0 * (c.forward_rate - 0.040) for c in cap.caplets)
        self.assertAlmostEqual(cap.total_price - flr.total_price, swap_pv, delta=5.0)

    def test_payer_receiver_swaption_parity(self) -> None:
        payer = price_european_swaption(forward_swap_rate=0.046, strike=0.042, kind="payer")
        rec = price_european_swaption(forward_swap_rate=0.046, strike=0.042, kind="receiver")
        expected = 10_000_000.0 * payer.annuity_pv01 * (0.046 - 0.042)
        self.assertAlmostEqual(payer.price - rec.price, expected, delta=5.0)

    def test_higher_vol_strictly_increases_swaption_price(self) -> None:
        low = price_european_swaption(volatility=0.18)
        high = price_european_swaption(volatility=0.30)
        self.assertGreater(high.price, low.price)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            black76_option_price(-0.01, 0.02, 1.0, 0.2)
        with self.assertRaises(ValueError):
            price_cap_floor([], strike=0.04, volatility=0.2)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        cap = price_cap_floor([0.042, 0.043, 0.044, 0.045], strike=0.042, volatility=0.24)
        swp = price_european_swaption()
        fake = MagicMock()
        fake.__enter__.return_value = fake
        fake.read.return_value = json.dumps(
            {"model": "qwen2.5-14b", "choices": [{"message": {"content": "Consider zero-cost collar to finance cap."}}]}
        ).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=fake):
            live = generate_rates_vol_memo(cap, swp)
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("zero-cost collar", live.memo)
        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            off = generate_rates_vol_memo(cap, swp, base_url="http://127.0.0.1:9/v1")
        self.assertEqual(off.source, "offline_fallback")
        self.assertIn("Rates Volatility Desk Memo", off.memo)

    def test_report_and_cli_with_lm_studio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "rates_vol.html"
            with patch("urllib.request.urlopen", side_effect=OSError("offline")):
                rc = cli_main(["--lm-studio", "--report", str(out)])
            self.assertEqual(rc, 0)
            html = out.read_text(encoding="utf-8")
            self.assertIn("<svg", html)
            self.assertIn("Caplet", html)


if __name__ == "__main__":
    unittest.main()
