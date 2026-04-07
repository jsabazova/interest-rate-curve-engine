# Interest Rate Curve Engine

A Python implementation of the core pricing and risk infrastructure used on
a rates trading desk: curve bootstrapping, derivative pricing, and PnL/risk
simulation.

---

## What this covers

| Module | Concept |
|--------|---------|
| `discount_curve.py` | Bootstrap a discount curve from deposits, FRAs, and swaps |
| `fra.py` | Price Forward Rate Agreements, compute fair FRA rates |
| `swap.py` | Price vanilla fixed-for-floating interest rate swaps |
| `risk.py` | DV01, scenario PnL, key-rate sensitivities |

---

## Background

Everything in interest rate pricing starts with one object: the **discount
curve**.  It maps a future time *t* to a **discount factor** D(t) — the
present value of $1 received at time *t*.

```
D(0.5) = 0.974  →  $1 in 6 months is worth $0.974 today
D(5.0) = 0.756  →  $1 in 5 years  is worth $0.756 today
```

We don't observe discount factors directly.  We **bootstrap** them from
market-quoted instruments in order of maturity:

```
Deposits  →  short end  (3M, 6M, 1Y)
FRAs      →  medium end (fixes the forward rate between two dates)
Swaps     →  long end   (2Y, 3Y, 5Y, 7Y, 10Y)
```

Each instrument adds one new pillar to the curve.  All derivative prices
follow from the curve.

---

## Project structure

```
rates_engine/
    __init__.py
    discount_curve.py   ← DiscountCurve class: bootstrap + queries
    fra.py              ← FRA pricing
    swap.py             ← Swap pricing (annuity, par rate, MTM)
    risk.py             ← DV01, scenario PnL, key-rate DV01

demo_bootstrap.py       ← Build a full curve from deposits + FRAs + swaps
demo_pricing.py         ← Price FRAs and swaps, show MTM after rate move
demo_risk.py            ← DV01, scenario PnL chart, key-rate bar chart
```

---

## Quickstart

```bash
pip install -r requirements.txt

python demo_bootstrap.py   # build the curve, plot zero rates + discount factors
python demo_pricing.py     # price FRAs and swaps, show PnL after a 50bp move
python demo_risk.py        # DV01, scenario analysis, key-rate sensitivities
```

---

## Key concepts

### Bootstrapping deposits

Deposits have a single cashflow at maturity.  Discount factor is direct:

```
D(T) = 1 / (1 + r * T)
```

### Bootstrapping FRAs

A FRA fixes a rate for a future period [t1, t2].  Given D(t1) already on
the curve:

```
D(t2) = D(t1) / (1 + fra_rate * (t2 - t1))
```

### Bootstrapping swaps (the real quant step)

A par swap has zero initial value, so fixed leg PV = floating leg PV:

```
c * Σ D(tᵢ) * dt  +  D(T)  =  1
```

All inner D(tᵢ) are already bootstrapped.  Solving for D(T):

```
D(T) = (1 − c * Σ_{i<n} D(tᵢ) * dt) / (1 + c * dt)
```

This is called sequential bootstrapping — the curve is solved one maturity
at a time from short to long.

### DV01

DV01 is the change in PV for a 1bp (+0.01%) parallel shift of the entire
curve.  It is the primary risk metric on a rates desk.

```
DV01 = PV(curve + 1bp) − PV(curve)
```

A receiver swap (receive fixed) has negative DV01: when rates rise, the
fixed income stream you receive is worth less.

### Key-rate DV01

Instead of shifting the whole curve, shift only one maturity bucket.  The
profile across buckets shows where along the curve the risk is concentrated.

---

## Design notes

**Log-linear interpolation** between discount factor pillars is the market
standard.  Discount factors are strictly positive and decay roughly
exponentially, so interpolating log(D) linearly in time avoids the negative
values that naive linear interpolation can produce for steep curves.

**Bootstrap order** mirrors real desk practice: short-end deposits are used
first (they directly give discount factors), then FRAs extend the curve to
the medium term, then swaps cover the long end.  Each instrument adds
exactly one unknown pillar to the curve.
