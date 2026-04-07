"""
Demo 2 — Pricing FRAs and interest rate swaps.

Shows:
  - Fair FRA rate vs agreed rate → mark-to-market PnL
  - Par swap rate from the curve
  - Swap PnL after a 50bp rate rise (rates went against a receiver swap)

Run:
    python demo_pricing.py
"""

import numpy as np
from rates_engine import (
    DiscountCurve,
    pv_fra, fra_rate_from_curve,
    par_swap_rate, pv_swap,
)

# ── Build the same curve as demo_bootstrap.py ─────────────────────────────────

def build_curve() -> DiscountCurve:
    curve = DiscountCurve()
    curve.bootstrap_deposits([
        (0.25, 0.052),
        (0.50, 0.053),
        (1.00, 0.055),
    ])
    curve.bootstrap_fra(1.0, 1.5, 0.056)
    curve.bootstrap_fra(1.5, 2.0, 0.057)
    for T, r in [(2.0, 0.0555), (3.0, 0.0560), (4.0, 0.0565),
                 (5.0, 0.0570), (6.0, 0.0572), (7.0, 0.0575),
                 (8.0, 0.0577), (9.0, 0.0578), (10.0, 0.0580)]:
        curve.bootstrap_swap(T, r)
    return curve

curve = build_curve()

# ── FRA pricing ───────────────────────────────────────────────────────────────

print("=" * 60)
print("  FRA Pricing")
print("=" * 60)

# We sold a 1x18 FRA (locked in 5.50% for the period 1Y→1.5Y).
# Market forward rate is now 5.60% → we are losing money.
fra_t1, fra_t2 = 1.0, 1.5
agreed_rate     = 0.0550
fair_rate       = fra_rate_from_curve(curve, fra_t1, fra_t2)

print(f"\n  FRA period      : {fra_t1:.1f}Y → {fra_t2:.1f}Y")
print(f"  Agreed rate     : {agreed_rate:.4%}")
print(f"  Fair (mkt) rate : {fair_rate:.4%}")

notional = 10_000_000.0
pnl = pv_fra(curve, fra_t1, fra_t2, agreed_rate, notional, pay_fixed=False)
print(f"  Notional        : ${notional:,.0f}")
print(f"  MTM PnL         : ${pnl:+,.2f}  "
      f"({'loss — mkt rate rose above agreed' if pnl < 0 else 'gain'})")

# ── Swap pricing ──────────────────────────────────────────────────────────────

print("\n" + "=" * 60)
print("  Swap Pricing")
print("=" * 60)

for maturity in [2.0, 5.0, 10.0]:
    rate = par_swap_rate(curve, maturity)
    print(f"  {maturity:4.0f}Y par swap rate : {rate:.4%}")

# Trade: entered a 5Y receiver swap (receive fixed) at par 2 weeks ago.
# Since then rates moved up 50bp → the swap has lost value.
swap_maturity  = 5.0
inception_rate = par_swap_rate(curve, swap_maturity)   # rate when we entered

print(f"\n  5Y receiver swap entered at par : {inception_rate:.4%}")

# Simulate a 50bp parallel rate rise since inception
from rates_engine import shift_curve
curve_up = shift_curve(curve, +50)

pv_now = pv_swap(curve_up, swap_maturity, inception_rate,
                 notional=10_000_000, receive_fixed=True)

print(f"  After +50bp rate move:")
print(f"    New 5Y par rate : {par_swap_rate(curve_up, swap_maturity):.4%}")
print(f"    Swap MTM PnL    : ${pv_now:+,.2f}  (loss — receiver swap hurts when rates rise)")

# ── Swap PnL across a range of rate moves ────────────────────────────────────

print("\n  Swap PnL for range of parallel shifts:")
print(f"  {'Shift':>8}   {'5Y par rate':>12}   {'PnL':>14}")
print("  " + "-" * 40)
for bps in [-100, -50, -25, 0, +25, +50, +100]:
    sc  = shift_curve(curve, bps)
    pnl = pv_swap(sc, swap_maturity, inception_rate,
                  notional=10_000_000, receive_fixed=True)
    new_rate = par_swap_rate(sc, swap_maturity)
    print(f"  {bps:>+7}bp   {new_rate:>12.4%}   ${pnl:>+13,.0f}")
