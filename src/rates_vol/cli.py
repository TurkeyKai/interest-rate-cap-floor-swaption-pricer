"""CLI entrypoint for Interest Rate Cap, Floor & Swaption Pricer."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import price_cap_floor, price_european_swaption
from .lm_studio import generate_rates_vol_memo
from .report import render_rates_vol_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rates-vol", description="Zero-dependency Cap, Floor & Swaption Pricer.")
    parser.add_argument("--strike", type=float, default=0.0425)
    parser.add_argument("--vol", type=float, default=0.24)
    parser.add_argument("--model-type", choices=["black76", "bachelier"], default="black76")
    parser.add_argument("--report", default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", default="http://localhost:1234/v1")
    parser.add_argument("--model", default="local-model")
    args = parser.parse_args(argv)

    fwds = [0.0410, 0.0415, 0.0420, 0.0425, 0.0430, 0.0432, 0.0435, 0.0438, 0.0440, 0.0442, 0.0445, 0.0448]
    vol = args.vol if args.model_type == "black76" else 0.0095
    cap = price_cap_floor(fwds, strike=args.strike, volatility=vol, kind="cap", model=args.model_type)
    swp = price_european_swaption(strike=args.strike, volatility=vol, kind="payer", model=args.model_type)
    print(
        f"Rates Vol ({args.model_type}): 3Y Cap={cap.total_price_bps:.1f} bps (${cap.total_price:,.0f}), "
        f"2Yx5Y Payer Swaption={swp.price_bps:.1f} bps (${swp.price:,.0f}), Delta1bp=${swp.delta_rate_1bp:+,.0f}"
    )
    if args.lm_studio:
        memo = generate_rates_vol_memo(cap, swp, base_url=args.lm_studio_url, model=args.model)
        print(f"\n[{memo.source} | {memo.model}]\n{memo.memo}")
    if args.report:
        render_rates_vol_report_html(cap, swp, args.report)
    return 0
