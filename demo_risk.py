"""
Demo 3 — Yield curve risk: DV01, scenario PnL, and key-rate sensitivities.

On a rates trading desk, risk management means answering three questions
every morning:
  1. How much do I lose per basis point move? (DV01)
  2. What is my PnL across a range of scenarios? (scenario analysis)
  3. Where along the curve is my risk concentrated? (key-rate DV01)

Run:
    python demo_risk.py
"""

import numpy as np
import matplotlib.pyplot as plt
from rates_engine import (
    DiscountCurve, shift_curve,
    par_swap_rate, pv_swap,
    dv01, scenario_pnl, key_rate_dv01,
)
from functools import partial


# ── Build curve ───────────────────────────────────────────────────────────────

def build_curve() -> DiscountCurve:
    curve = DiscountCurve()
    curve.bootstrap_deposits([
        (0.25, 0.052), (0.50, 0.053), (1.00, 0.055),
    ])
    curve.bootstrap_fra(1.0, 1.5, 0.056)
    curve.bootstrap_fra(1.5, 2.0, 0.057)
    for T, r in [(2.0, 0.0555), (3.0, 0.0560), (4.0, 0.0565),
                 (5.0, 0.0570), (6.0, 0.0572), (7.0, 0.0575),
                 (8.0, 0.0577), (9.0, 0.0578), (10.0, 0.0580)]:
        curve.bootstrap_swap(T, r)
    return curve

curve = build_curve()

# ── Portfolio: two receiver swaps ─────────────────────────────────────────────
#
# Position 1: receive fixed on $10M 5Y swap, entered at par
# Position 2: receive fixed on $5M  10Y swap, entered at par
#
# Both receiver swaps lose money when rates rise (positive DV01 in rate terms
# = negative DV01 in PnL terms because PV falls as rates rise).

N1, T1, r1 = 10_000_000.0, 5.0,  par_swap_rate(curve, 5.0)
N2, T2, r2 =  5_000_000.0, 10.0, par_swap_rate(curve, 10.0)

def portfolio_pv(curve: DiscountCurve) -> float:
    return (pv_swap(curve, T1, r1, N1, receive_fixed=True) +
            pv_swap(curve, T2, r2, N2, receive_fixed=True))

print("=" * 60)
print("  Portfolio Risk Report")
print("=" * 60)
print(f"\n  Position 1 : receive fixed  5Y  ${N1:,.0f}  @ {r1:.4%}")
print(f"  Position 2 : receive fixed 10Y  ${N2:,.0f}  @ {r2:.4%}")
print(f"  Base PV    : ${portfolio_pv(curve):+,.2f}  (zero at inception by construction)")

# ── DV01 ──────────────────────────────────────────────────────────────────────

total_dv01 = dv01(curve, portfolio_pv)
dv01_5y    = dv01(curve, lambda curve: pv_swap(curve, T1, r1, N1, receive_fixed=True))
dv01_10y   = dv01(curve, lambda curve: pv_swap(curve, T2, r2, N2, receive_fixed=True))

print(f"\n  DV01 (per 1bp parallel shift):")
print(f"    5Y swap  : ${dv01_5y:+,.2f}")
print(f"    10Y swap : ${dv01_10y:+,.2f}")
print(f"    Total    : ${total_dv01:+,.2f}")
print(f"  (Negative = lose money when rates rise — expected for receiver swaps)")

# ── Scenario PnL ──────────────────────────────────────────────────────────────

shifts = np.arange(-150, 155, 10)
pnl    = scenario_pnl(curve, portfolio_pv, shifts)

print(f"\n  Scenario PnL  (selected shifts):")
print(f"  {'Shift':>8}   {'PnL':>14}")
print("  " + "-" * 26)
for s, p in zip(shifts, pnl):
    if s % 50 == 0:
        print(f"  {s:>+7}bp   ${p:>+13,.0f}")

# ── Key-rate DV01 ─────────────────────────────────────────────────────────────

buckets  = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0]
kr_dv01  = key_rate_dv01(curve, portfolio_pv, buckets)

print(f"\n  Key-rate DV01 (1bp shift at each maturity bucket only):")
print(f"  {'Bucket':>8}   {'KR-DV01':>14}")
print("  " + "-" * 26)
for t, kd in kr_dv01.items():
    print(f"  {t:>7.2f}Y   ${kd:>+13,.2f}")
print(f"  {'Sum':>8}   ${sum(kr_dv01.values()):>+13,.2f}  (≈ total DV01 ${total_dv01:+,.2f})")

# ── Plot ──────────────────────────────────────────────────────────────────────

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle("Portfolio Risk — Two Receiver Swaps ($10M 5Y + $5M 10Y)",
             fontsize=13, fontweight="bold")

# Scenario PnL
axes[0].plot(shifts, pnl / 1000, color="steelblue", linewidth=2)
axes[0].axhline(0, color="black", linewidth=0.8, linestyle="--")
axes[0].axvline(0, color="gray",  linewidth=0.8, linestyle=":")
axes[0].fill_between(shifts, pnl / 1000, 0,
                     where=(pnl < 0), alpha=0.2, color="red",   label="Loss")
axes[0].fill_between(shifts, pnl / 1000, 0,
                     where=(pnl > 0), alpha=0.2, color="green", label="Gain")
axes[0].set_title("Scenario PnL vs Parallel Shift")
axes[0].set_xlabel("Rate shift (bps)")
axes[0].set_ylabel("PnL ($000s)")
axes[0].legend()
axes[0].grid(alpha=0.3)

# Key-rate DV01
kts  = list(kr_dv01.keys())
kvs  = list(kr_dv01.values())
cols = ["red" if v < 0 else "green" for v in kvs]
axes[1].bar([str(t) for t in kts], kvs, color=cols, alpha=0.7)
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_title("Key-Rate DV01 by Maturity Bucket")
axes[1].set_xlabel("Maturity (years)")
axes[1].set_ylabel("KR-DV01 ($)")
axes[1].tick_params(axis="x", rotation=45)
axes[1].grid(alpha=0.3, axis="y")

plt.tight_layout()
plt.savefig("risk_report.png", dpi=150)
plt.show()
print("\nPlot saved to risk_report.png")
