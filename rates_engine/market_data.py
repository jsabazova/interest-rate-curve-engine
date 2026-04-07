"""
Centralised market data for the demo notebook.

In production this would be fetched from a market data feed (Bloomberg,
Refinitiv) or a database.  Here it is hardcoded so the notebook is
self-contained and reproducible.

All rates are annualised, expressed as decimals (0.052 = 5.20%).
"""

# ── Deposit rates: (maturity in years, rate) ─────────────────────────────────
# Short end of the curve — directly give one discount factor each.
deposits = [
    (0.25, 0.052),   # 3M  5.20%
    (0.50, 0.053),   # 6M  5.30%
    (1.00, 0.055),   # 1Y  5.50%
]

# ── FRA rates: (start year, end year, rate) ───────────────────────────────────
# Medium term — each FRA fixes the forward rate for one future period.
fras = [
    (1.0, 1.5, 0.056),   # 1x18  5.60%
    (1.5, 2.0, 0.057),   # 18x24 5.70%
]

# ── Par swap rates: (maturity in years, rate) ─────────────────────────────────
# Long end — bootstrapped sequentially from 2Y to 10Y.
# Annual pillars so every inner cashflow falls on a known pillar.
swaps = [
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
