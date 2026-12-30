"""Zero-dependency local LM Studio Rates Volatility Desk Memo generator."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import CapFloorResult, SwaptionResult


@dataclass(frozen=True)
class RatesVolDeskMemo:
    """Structured Rates Volatility Desk memo from local LM Studio or offline fallback."""

    source: str
    model: str
    memo: str


def _offline_fallback(cap: CapFloorResult, swaption: SwaptionResult) -> str:
    moneyness_bps = (swaption.forward_swap_rate - swaption.strike) * 10_000.0
    m_label = "ATM" if abs(moneyness_bps) < 5.0 else ("ITM" if moneyness_bps > 0 else "OTM")
    return (
        f"Rates Volatility Desk Memo (Deterministic Offline Fallback) — {swaption.option_expiry_years:.0f}Y×{swaption.swap_tenor_years:.0f}Y {m_label}\n"
        f"- {cap.kind.title()} ({cap.model}): Upfront={cap.total_price_bps:.1f} bps (${cap.total_price:,.0f} on ${cap.notional:,.0f}), "
        f"Total Vega=${cap.total_vega:,.0f}.\n"
        f"- European {swaption.kind.title()} Swaption ({swaption.option_expiry_years:.0f}Y×{swaption.swap_tenor_years:.0f}Y): "
        f"Premium={swaption.price_bps:.1f} bps (${swaption.price:,.0f}), Swap Annuity={swaption.annuity_pv01:.4f}, Delta/1bp=${swaption.delta_rate_1bp:+,.0f}.\n"
        f"- Hedging Note: Match caplet/swaption delta via SOFR swaps and evaluate a zero-cost collar by selling an OTM floor.\n"
        f"- Model Risk: Switch to Bachelier (Normal) vol whenever forward rates approach zero or invert sharply."
    )


def generate_rates_vol_memo(
    cap: CapFloorResult,
    swaption: SwaptionResult,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> RatesVolDeskMemo:
    """Call local LM Studio OpenAI-compatible endpoint for a Rates Vol desk memo."""
    url = base_url.rstrip("/") + "/chat/completions"
    prompt = (
        "You are an Interest Rate Derivatives Volatility Strategist. Write a 4-bullet desk hedging memo:\n"
        f"Cap: {cap.total_price_bps:.1f} bps (${cap.total_price:,.0f}), strike={cap.strike:.2%}, vega=${cap.total_vega:,.0f}\n"
        f"Swaption ({swaption.option_expiry_years:.0f}Yx{swaption.swap_tenor_years:.0f}Y {swaption.kind}): "
        f"{swaption.price_bps:.1f} bps (${swaption.price:,.0f}), fwd={swaption.forward_swap_rate:.2%}, delta1bp=${swaption.delta_rate_1bp:,.0f}"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a senior Interest Rate Derivatives Quant."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 350,
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        return RatesVolDeskMemo(source="lm_studio", model=data.get("model", model), memo=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        return RatesVolDeskMemo(source="offline_fallback", model="deterministic-rates-vol", memo=_offline_fallback(cap, swaption))
