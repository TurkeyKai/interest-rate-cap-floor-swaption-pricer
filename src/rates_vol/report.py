"""Warm editorial HTML + inline SVG report for Interest Rate Caps, Floors & Swaptions."""

from __future__ import annotations

from pathlib import Path

from .engine import CapFloorResult, SwaptionResult


def render_rates_vol_report_html(
    cap: CapFloorResult,
    swaption: SwaptionResult,
    output_path: str | Path,
) -> str:
    """Render standalone warm editorial SVG report showing caplet strip valuation."""
    w, h = 760, 270
    pad_l, pad_r, pad_t, pad_b = 64, 30, 34, 44
    max_p = max(1.0, max(c.price for c in cap.caplets))
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    n = len(cap.caplets)
    bar_w = max(8.0, plot_w / max(1, n) - 6.0)

    bars = []
    for i, c in enumerate(cap.caplets):
        x = pad_l + i * (plot_w / max(1, n)) + 3.0
        bh = (c.price / max_p) * plot_h
        y = pad_t + plot_h - bh
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3" fill="#c2410c"/>'
            f'<text x="{x + bar_w/2:.1f}" y="{h - 18}" text-anchor="middle" font-size="10" fill="#7c5a44">{c.reset_years:.2f}Y</text>'
        )

    rows = "\n".join(
        f"<tr><td>{c.reset_years:.2f}Y → {c.pay_years:.2f}Y</td><td>{c.forward_rate:.3%}</td>"
        f"<td>{c.discount_factor:.5f}</td><td>${c.price:,.2f}</td><td>${c.vega_per_1vol:,.2f}</td></tr>"
        for c in cap.caplets[:12]
    )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Interest Rate Cap, Floor &amp; Swaption Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#3d2b1f;max-width:860px;margin:32px auto;padding:0 20px}}
.card{{background:#fffdf9;border:1px solid #efd8c2;border-radius:14px;padding:22px;margin-bottom:20px}}
h1{{color:#7c2d12;margin:0 0 6px}} .sub{{color:#7c5a44;font-size:14px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}}
.kpi{{background:#fff5ea;border:1px solid #f3d5b5;border-radius:10px;padding:12px}}
.kpi b{{display:block;font-size:19px;color:#9a3412}} .kpi span{{font-size:12px;color:#7c5a44}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{padding:8px;border-bottom:1px solid #f1dfd0;text-align:right}}
th:first-child,td:first-child{{text-align:left}} th{{color:#7c2d12;background:#fff5ea}}
</style></head><body>
<div class="card">
<h1>Interest Rate Cap, Floor &amp; Swaption Analytics</h1>
<div class="sub">Model: {cap.model.upper()} · Notional: ${cap.notional:,.0f} · Cap Strike: {cap.strike:.2%} · Swaption: {swaption.option_expiry_years:.0f}Y×{swaption.swap_tenor_years:.0f}Y {swaption.kind.title()}</div>
<div class="kpis">
  <div class="kpi"><span>{cap.kind.title()} Premium</span><b>{cap.total_price_bps:.1f} bps</b></div>
  <div class="kpi"><span>{cap.kind.title()} Total Vega</span><b>${cap.total_vega:,.0f}</b></div>
  <div class="kpi"><span>Swaption Premium</span><b>{swaption.price_bps:.1f} bps</b></div>
  <div class="kpi"><span>Swaption Delta (1bp)</span><b>${swaption.delta_rate_1bp:+,.0f}</b></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Caplet Valuation Strip">
  <rect x="0" y="0" width="{w}" height="{h}" rx="10" fill="#fffaf3" stroke="#f0d9c2"/>
  <text x="{pad_l}" y="22" font-size="12" font-weight="700" fill="#7c2d12">Quarterly Caplet PV Profile ($)</text>
  {''.join(bars)}
</svg>
</div>
<div class="card">
<table><thead><tr><th>Period</th><th>Forward Rate</th><th>Discount Factor</th><th>Caplet PV</th><th>Vega (+1 vol)</th></tr></thead>
<tbody>{rows}</tbody></table>
</div></body></html>"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return html
