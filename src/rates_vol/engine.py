"""Pure-Python Black-76 (Lognormal) & Bachelier (Normal) Cap, Floor & Swaption Engine."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


@dataclass(frozen=True)
class CapletPrice:
    """Single caplet or floorlet valuation."""

    reset_years: float
    pay_years: float
    forward_rate: float
    discount_factor: float
    price: float
    vega_per_1vol: float


@dataclass(frozen=True)
class CapFloorResult:
    """Complete Cap or Floor valuation across scheduled caplets/floorlets."""

    kind: str                 # "cap" or "floor"
    model: str                # "black76" or "bachelier"
    notional: float
    strike: float
    volatility: float
    total_price: float
    total_price_bps: float
    total_vega: float
    caplets: list[CapletPrice]


@dataclass(frozen=True)
class SwaptionResult:
    """European Payer or Receiver Swaption valuation & annuity Greeks."""

    kind: str                 # "payer" or "receiver"
    model: str                # "black76" or "bachelier"
    option_expiry_years: float
    swap_tenor_years: float
    forward_swap_rate: float
    strike: float
    annuity_pv01: float
    price: float
    price_bps: float
    vega_per_1vol: float
    delta_rate_1bp: float


def black76_option_price(
    forward: float,
    strike: float,
    expiry: float,
    vol: float,
    is_call: bool = True,
) -> tuple[float, float]:
    """Undiscounted Black-76 option price and vega per +1% lognormal vol."""
    if forward <= 0 or strike <= 0 or expiry <= 0 or vol <= 0:
        raise ValueError("Black-76 requires strictly positive forward, strike, expiry, and vol.")
    rt = vol * math.sqrt(expiry)
    d1 = (math.log(forward / strike) + 0.5 * rt * rt) / rt
    d2 = d1 - rt
    if is_call:
        px = forward * _norm_cdf(d1) - strike * _norm_cdf(d2)
    else:
        px = strike * _norm_cdf(-d2) - forward * _norm_cdf(-d1)
    vega_1pct = forward * _norm_pdf(d1) * math.sqrt(expiry) * 0.01
    return px, vega_1pct


def bachelier_option_price(
    forward: float,
    strike: float,
    expiry: float,
    normal_vol: float,
    is_call: bool = True,
) -> tuple[float, float]:
    """Undiscounted Bachelier (Normal) option price (negative-rate safe) & vega per +1 bp vol."""
    if expiry <= 0 or normal_vol <= 0:
        raise ValueError("Bachelier requires positive expiry and normal_vol.")
    sig_t = normal_vol * math.sqrt(expiry)
    d = (forward - strike) / sig_t
    if is_call:
        px = (forward - strike) * _norm_cdf(d) + sig_t * _norm_pdf(d)
    else:
        px = (strike - forward) * _norm_cdf(-d) + sig_t * _norm_pdf(d)
    vega_1bp = math.sqrt(expiry) * _norm_pdf(d) * 0.0001
    return px, vega_1bp


def price_cap_floor(
    forward_rates: Sequence[float],
    strike: float,
    volatility: float,
    notional: float = 10_000_000.0,
    accrual: float = 0.25,
    kind: str = "cap",
    model: str = "black76",
) -> CapFloorResult:
    """Price an interest-rate Cap or Floor as a strip of caplets/floorlets."""
    if kind not in ("cap", "floor") or model not in ("black76", "bachelier"):
        raise ValueError("kind must be 'cap'|'floor' and model must be 'black76'|'bachelier'.")
    if not forward_rates or notional <= 0:
        raise ValueError("forward_rates must be non-empty and notional positive.")

    is_call = kind == "cap"
    df = 1.0
    caplets: list[CapletPrice] = []
    tot_px = 0.0
    tot_vega = 0.0
    for idx, fwd in enumerate(forward_rates):
        t_reset = (idx + 1) * accrual
        t_pay = t_reset + accrual
        df /= (1.0 + fwd * accrual)
        if model == "black76":
            unit_px, unit_v = black76_option_price(fwd, strike, t_reset, volatility, is_call=is_call)
        else:
            unit_px, unit_v = bachelier_option_price(fwd, strike, t_reset, volatility, is_call=is_call)
        c_px = notional * accrual * df * unit_px
        c_v = notional * accrual * df * unit_v
        tot_px += c_px
        tot_vega += c_v
        caplets.append(
            CapletPrice(
                reset_years=round(t_reset, 3),
                pay_years=round(t_pay, 3),
                forward_rate=round(fwd, 5),
                discount_factor=round(df, 6),
                price=round(c_px, 2),
                vega_per_1vol=round(c_v, 2),
            )
        )

    return CapFloorResult(
        kind=kind,
        model=model,
        notional=notional,
        strike=strike,
        volatility=volatility,
        total_price=round(tot_px, 2),
        total_price_bps=round((tot_px / notional) * 10_000.0, 2),
        total_vega=round(tot_vega, 2),
        caplets=caplets,
    )


def price_european_swaption(
    option_expiry_years: float = 2.0,
    swap_tenor_years: float = 5.0,
    forward_swap_rate: float = 0.042,
    strike: float = 0.042,
    volatility: float = 0.24,
    discount_rate: float = 0.041,
    notional: float = 10_000_000.0,
    pay_freq: int = 2,
    kind: str = "payer",
    model: str = "black76",
) -> SwaptionResult:
    """Price a European Payer or Receiver Swaption using swap annuity PV01 scaling."""
    if kind not in ("payer", "receiver") or model not in ("black76", "bachelier"):
        raise ValueError("Invalid swaption kind or model.")
    n_pay = max(1, int(round(swap_tenor_years * pay_freq)))
    dt = 1.0 / pay_freq
    annuity = sum(dt * math.exp(-discount_rate * (option_expiry_years + k * dt)) for k in range(1, n_pay + 1))
    is_call = kind == "payer"

    def _unit(f: float) -> tuple[float, float]:
        if model == "black76":
            return black76_option_price(f, strike, option_expiry_years, volatility, is_call=is_call)
        return bachelier_option_price(f, strike, option_expiry_years, volatility, is_call=is_call)

    u_px, u_vega = _unit(forward_swap_rate)
    u_up, _ = _unit(forward_swap_rate + 0.0001)
    u_dn, _ = _unit(forward_swap_rate - 0.0001)
    delta_1bp = notional * annuity * 0.5 * (u_up - u_dn)
    px = notional * annuity * u_px
    vega = notional * annuity * u_vega

    return SwaptionResult(
        kind=kind,
        model=model,
        option_expiry_years=option_expiry_years,
        swap_tenor_years=swap_tenor_years,
        forward_swap_rate=forward_swap_rate,
        strike=strike,
        annuity_pv01=round(annuity, 6),
        price=round(px, 2),
        price_bps=round((px / notional) * 10_000.0, 2),
        vega_per_1vol=round(vega, 2),
        delta_rate_1bp=round(delta_1bp, 2),
    )
