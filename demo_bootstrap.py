"""
Demo 1 — Bootstrapping the yield curve from market instruments.

We build the curve in three steps that mirror a real rates desk:
  1. Short end  : deposit rates (3M, 6M, 1Y)
  2. Medium end : FRA rates     (1x4, 4x7, 7x10 — i.e. quarterly forwards)
  3. Long end   : swap rates    (2Y, 3Y, 5Y, 7Y, 10Y)

Output: discount factors, zero rates, and a plot of the full curve.

Run:
    python demo_bootstrap.py
"""

import numpy as np
import matplotlib.pyplot as plt
from rates_engine import DiscountCurve

# ── Market data (illustrative, not real market quotes) ────────────────────────

deposit_rates = [
    (0.25, 0.052),   # 3M deposit  5.20%
    (0.50, 0.053),   # 6M deposit  5.30%
    (1.00, 0.055),   # 1Y deposit  5.50%
]

# FRA rates: (start_year, end_year, rate)
# e.g. (1.0, 1.5) = "1x18" FRA — fixes the rate for the period 1Y to 1.5Y
fra_rates = [
    (1.0, 1.5, 0.056),
    (1.5, 2.0, 0.057),
]

# Par swap rates: (maturity_years, rate)
# Annual pillars from 2Y to 10Y — no gaps, so each inner cashflow
# falls on an already-bootstrapped pillar and the verification is exact.
swap_rates = [
    (2.0,  0.0555),
    (3.0,  0.0560),
    (4.0,  0.0565),
    (5.0,  0.0570),
    (6.0,  0.0572),
    (7.0,  0.0575),
    (8.0,  0.0577),
    (9.0,  0.0578),
    (10.0, 0.0580),
]

# ── Bootstrap ─────────────────────────────────────────────────────────────────

curve = DiscountCurve()

print("=" * 55)
print("  Bootstrapping the yield curve")
print("=" * 55)

# Step 1: deposits
print("\n[1/3] Deposits")
curve.bootstrap_deposits(deposit_rates)
for T, r in deposit_rates:
    D = curve.discount(T)
    z = curve.zero_rate(T)
    print(f"  T={T:.2f}y   rate={r:.3%}   D={D:.6f}   zero={z:.4%}")

# Step 2: FRAs
print("\n[2/3] FRAs")
for t1, t2, rate in fra_rates:
    curve.bootstrap_fra(t1, t2, rate)
    D  = curve.discount(t2)
    z  = curve.zero_rate(t2)
    fwd = curve.forward_rate(t1, t2)
    print(f"  {t1:.1f}x{t2:.1f}   FRA rate={rate:.3%}   D({t2:.1f})={D:.6f}   "
          f"zero={z:.4%}   fwd={fwd:.4%}")

# Step 3: swaps
print("\n[3/3] Swaps")
for T, rate in swap_rates:
    curve.bootstrap_swap(T, rate)
    D = curve.discount(T)
    z = curve.zero_rate(T)
    print(f"  T={T:4.1f}y   swap={rate:.3%}   D={D:.6f}   zero={z:.4%}")

# ── Verify: implied par swap rates should match inputs ────────────────────────

print("\n  Verification — implied par rates vs market inputs:")
from rates_engine import par_swap_rate
for T, mkt_rate in swap_rates:
    implied = par_swap_rate(curve, T)
    print(f"  T={T:4.1f}y   market={mkt_rate:.4%}   implied={implied:.4%}   "
          f"diff={abs(implied - mkt_rate)*10000:.2f}bp")

# ── Plot ──────────────────────────────────────────────────────────────────────

times      = np.linspace(0.25, 10.0, 200)
curve_data = curve.sample(times)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle("Bootstrapped Yield Curve", fontsize=14, fontweight="bold")

axes[0].plot(curve_data["times"], curve_data["zero_rates"] * 100, color="steelblue")
axes[0].set_title("Zero Rates")
axes[0].set_xlabel("Maturity (years)")
axes[0].set_ylabel("Zero rate (%)")
axes[0].grid(alpha=0.3)

axes[1].plot(curve_data["times"], curve_data["discounts"], color="darkorange")
axes[1].set_title("Discount Factors")
axes[1].set_xlabel("Maturity (years)")
axes[1].set_ylabel("D(t)")
axes[1].grid(alpha=0.3)

plt.tight_layout()
plt.savefig("curve_bootstrap.png", dpi=150)
plt.show()
print("\nPlot saved to curve_bootstrap.png")
