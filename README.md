# Interest Rate Cap, Floor & European Swaption Pricer

[![CI](https://github.com/TurkeyKai/interest-rate-cap-floor-swaption-pricer/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/interest-rate-cap-floor-swaption-pricer/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Black-76 (Lognormal) & Bachelier (Normal / Negative-Rate Safe) Rates Volatility Engine + Local LM Studio Brief (English + 中文详解)**  
> Zero-dependency institutional rates derivatives library pricing **Interest Rate Caps, Floors, Collars**, and **European Payer/Receiver Swaptions**, verifying exact **Cap-Floor Parity** & **Swaption Parity**, exporting warm SVG caplet strips, and generating **local LM Studio** hedging briefs.  
> 零第三方依赖利率衍生品波动率定价库，同时支持 **Black-76 对数正态模型** 与 **Bachelier 负利率兼容正态模型**，覆盖利率上限（Cap）、利率下限（Floor）与欧式互换期权（Swaption），内置暖色调 SVG 报告与本地 LM Studio 交易台简报。

---

## Core Formulas | 核心定价模型

$$\text{Cap} = \sum_{i=1}^{N} N_0 \tau_i P(0, T_i) \cdot \text{Black76}(F_i, K, T_{i-1}, \sigma), \qquad \text{Cap} - \text{Floor} = \text{Swap}_{\text{pay-fixed}}$$
$$\text{Swaption} = N_0 \cdot A_{T_0, T_n} \cdot \text{Option}(S_0, K, T_0, \sigma), \qquad A_{T_0, T_n} = \sum_{k=1}^{m} \Delta t_k P(0, t_k)$$

---

## Beginner-Friendly Step-by-Step Guide (EN + 中文详解)

1. **Step 1 — Price a Cap as a Strip of Caplets (`price_cap_floor`) (将利率上限拆解为逐期 Caplet)**  
   A 3-year floating-rate borrower buys a **Cap** so interest payments never exceed strike $K$. Each quarterly reset is priced as an individual call option on the forward SOFR rate.
2. **Step 2 — Compare Black-76 vs. Bachelier Normal Model (对比对数正态与 Bachelier 正态模型)**  
   Black-76 requires strictly positive rates ($F, K > 0$), whereas **Bachelier** works seamlessly even in negative or near-zero rate regimes.
3. **Step 3 — Value European Swaptions (`price_european_swaption`) (定价欧式互换期权与年金久期)**  
   A $2\text{Y} \times 5\text{Y}$ Payer Swaption gives the right in 2 years to enter a 5-year pay-fixed swap; its dollar value scales directly by the forward swap annuity $A_{T_0, T_n}$.
4. **Step 4 — Run CLI, SVG Report & Local LM Studio Brief (一键生成报告与本地 LM Studio 简报)**
   ```bash
   PYTHONPATH=src python3 -m rates_vol --strike 0.0425 --vol 0.24 --lm-studio --report docs/sample_report.html
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```
