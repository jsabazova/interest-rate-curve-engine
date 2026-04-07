# Student Notes — Interest Rate Curve Engine

These notes explain what this project does, why it matters, and how to read
the output — assuming you have a software background but no finance background.

---

## How to run it

```bash
# 1. Install dependencies (numpy, matplotlib)
pip install -r requirements.txt

# 2. Run the three demos in order
python demo_bootstrap.py   # build the curve
python demo_pricing.py     # price derivatives
python demo_risk.py        # measure risk
```

Each script prints results to the terminal and saves a chart as a .png file.
Start with `demo_bootstrap.py` — the other two depend on the same curve.

---

## Part 1 — The discount curve

### What problem are we solving?

Imagine a bank wants to price a loan that pays back in 5 years.
The question is: **what is $1 received in 5 years worth today?**

The answer is not $1, because:
- You could invest money today and earn interest
- There is a risk the borrower defaults
- Inflation erodes purchasing power over time

The **discount factor** D(t) gives you the answer:

```
D(t) = present value of $1 received at time t
```

Examples from the demo output:

```
D(1Y)  = 0.9479   →  $1 in 1 year  is worth $0.9479 today
D(5Y)  = 0.7575   →  $1 in 5 years is worth $0.7575 today
D(10Y) = 0.5677   →  $1 in 10 years is worth $0.5677 today
```

The further away the payment, the less it is worth today.
The discount curve is just a table of these values for every maturity.

### What is a zero rate?

The zero rate is the annual interest rate that produces the discount factor:

```
D(t) = e^(-r * t)     →     r = -ln(D(t)) / t
```

It answers: "what annual return would I need to turn $0.9479 today into $1
in one year?" Answer: 5.35%.

Zero rates from the demo:

```
1Y zero rate  = 5.35%
5Y zero rate  = 5.55%
10Y zero rate = 5.66%
```

Rates are higher for longer maturities because locking up money for longer
is riskier. This upward slope is called a **normal yield curve**.

### What is bootstrapping?

We can't observe discount factors directly. We can only observe the rates
that banks quote each other in the market.

**Bootstrapping** is the process of reverse-engineering discount factors
from market quotes, one maturity at a time.

Think of it like solving a puzzle left-to-right:
- Use the 3M deposit rate to get D(0.25)
- Use the 6M deposit rate to get D(0.5)
- Use the 1Y deposit rate to get D(1.0)
- Use the 1x1.5Y FRA rate (and D(1.0) we already know) to get D(1.5)
- Continue until the full curve is built

The verification at the end of `demo_bootstrap.py` confirms accuracy:

```
T= 5.0y   market=5.7000%   implied=5.7000%   diff=0.00bp
```

"0.00bp" means the bootstrapped curve perfectly reproduces every market
quote it was built from. If you gave this curve back to the bank, they
would quote you exactly the same rates.

### The three types of instruments

**Deposits (short end: 3M to 1Y)**

A deposit is the simplest instrument. You lend $1M to a bank for 6 months
at 5.30%. At the end you receive $1M × (1 + 5.30% × 0.5) = $1,026,500.

From this we get the discount factor directly:
```
D(0.5) = 1 / (1 + 0.053 × 0.5) = 0.9742
```

**FRAs — Forward Rate Agreements (medium term: 1Y to 2Y)**

A FRA is a contract that locks in an interest rate for a *future* period.
For example, a "1x18 FRA" fixes the rate for the period from 1 year to
1.5 years from now.

If I agree today to borrow at 5.60% starting in 1 year, then in 1 year
the actual market rate might be 5.80%. My FRA saved me 0.20%.

We use the FRA rate and D(1.0) to solve for D(1.5):
```
D(1.5) = D(1.0) / (1 + FRA rate × 0.5)
```

**Swaps (long end: 2Y to 10Y)**

A swap is the most common interest rate derivative. Two parties agree to:
- One side pays a **fixed** rate every year (e.g. 5.70%)
- Other side pays a **floating** rate (whatever the market rate is each year)

At inception the two sides are equal in value — the swap is worth zero.
This tells us the discount factor for the final maturity.

The swap bootstrapping equation (solving for D(T)):
```
D(T) = (1  −  fixed_rate × sum of all inner D(t)) / (1 + fixed_rate)
```

This is called *sequential* bootstrapping because each swap maturity
builds on the discount factors from all shorter maturities.

---

## Part 2 — Pricing derivatives

Once you have the discount curve, you can price any interest rate derivative.

### FRA mark-to-market

From `demo_pricing.py`:

```
FRA period      : 1.0Y → 1.5Y
Agreed rate     : 5.5000%
Fair (mkt) rate : 5.6000%
MTM PnL         : $-1,061.90
```

Imagine you entered a FRA six months ago agreeing to borrow at 5.50%
starting in 1 year. Today the market thinks the rate will be 5.60%.

You locked in 5.50% — but you could now lock in 5.60% if you entered
today. This means your FRA is worth slightly less than zero to you
(you're paying below-market). The loss is $1,062 on a $10M notional.

Formula:
```
PnL = Notional × (forward_rate − agreed_rate) × period × D(end)
    = 10,000,000 × (5.60% − 5.50%) × 0.5 × D(1.5)
    = −$1,062
```

### Swap mark-to-market

From `demo_pricing.py`:

```
5Y receiver swap entered at par : 5.7000%
After +50bp rate move:
  New 5Y par rate : 6.2287%
  Swap MTM PnL    : $-221,734.56
```

You entered a swap where you **receive** 5.70% fixed and **pay** floating.
Now rates have risen 50bp (0.50%). The new market rate for a 5Y swap is
6.23%.

You are receiving 5.70% when you could have locked in 6.23%. Your fixed
income stream is worth less relative to what you have to pay floating.
Loss: $221,735.

The PnL table shows the full picture:

```
Shift    PnL
-100bp   +$459,685   (rates fell — receiver benefits)
 -50bp   +$227,096
  +0bp          $0
 +50bp   -$221,735
+100bp   -$438,238   (rates rose — receiver loses)
```

Notice: the gain from -100bp ($459k) is slightly bigger than the loss
from +100bp ($438k). This asymmetry is called **convexity** — one of the
most important concepts in fixed income.

---

## Part 3 — Risk

### DV01

DV01 stands for "Dollar Value of a Basis Point."

It answers: **how much money do I make or lose if all interest rates
move by 0.01% (1 basis point)?**

From `demo_risk.py`:

```
DV01 (per 1bp parallel shift):
  5Y swap  : $-4,487
  10Y swap : $-3,925
  Total    : $-8,411
```

The total portfolio loses $8,411 for every 1bp rise in rates.
If rates rose 10bp in a day, you'd lose about $84,110.
If rates rose 100bp (a very large move), you'd lose around $813k.

**Why is DV01 negative?**

Both positions are receiver swaps (receive fixed, pay floating).
When rates rise:
- The fixed income you receive is worth less (priced at old low rates)
- The floating you pay resets to higher rates

You lose money. Hence negative DV01.

A payer swap (pay fixed, receive floating) would have a positive DV01 —
it gains when rates rise.

### Scenario PnL

```
Shift     PnL
-150bp   +$1,328,894   ← rates fall a lot, you win big
-100bp     +$870,703
 -50bp     +$427,935
  +0bp           $0
 +50bp     -$413,669
+100bp     -$813,616
+150bp   -$1,200,359   ← rates rise a lot, you lose
```

This is the risk manager's daily tool. Every morning the desk asks:
"What happens to my book if rates move by X?" This table answers that.

The convexity is visible again: the +$1.33M gain at -150bp is larger
than the -$1.20M loss at +150bp. For a receiver swap, this is always true.

### Key-rate DV01

A parallel shift moves every rate by the same amount. But in reality,
short rates and long rates often move differently. The key-rate DV01
shows where along the curve the risk actually lives.

```
Bucket    KR-DV01
  1.00Y    $-82
  2.00Y    $-154
  3.00Y    $-219
  4.00Y    $-276
  5.00Y   $-4,112   ← most risk here (5Y swap maturity)
  7.00Y    $-137
 10.00Y   $-3,002   ← second largest (10Y swap maturity)
```

Most of the risk is at 5Y and 10Y — exactly where the two swap maturities
sit. The small numbers at 1Y–4Y come from the intermediate coupon payments
on the swaps.

This tells the trader: "if 5Y rates rise but 10Y rates don't, I lose
$4,112 per basis point. If only 10Y rates move, I lose $3,002."

---

## The big picture

Here is the full chain from raw market data to risk numbers:

```
Market quotes
  (deposit rates, FRA rates, swap rates)
         │
         ▼
   Bootstrapping
  (solve for D(t) at each maturity)
         │
         ▼
  Discount Curve
  D(t) for every t from 0 to 10Y
         │
         ├──▶  Pricing
         │     FRA value, swap MTM, any derivative
         │
         └──▶  Risk
               DV01, scenario PnL, key-rate profile
```

Every number on a rates trading desk flows from this chain.
The curve is rebuilt every morning from fresh market quotes,
all positions are repriced, and the risk report is on the desk
before the market opens.

---

## Glossary

| Term | Plain English |
|------|--------------|
| Discount factor D(t) | Value today of $1 paid at time t |
| Zero rate | Annual interest rate implied by D(t) |
| Forward rate | Rate the market expects between two future dates |
| Bootstrapping | Solving the curve one maturity at a time from market quotes |
| Deposit | Short-term loan with one payment at maturity |
| FRA | Contract that locks in a future interest rate |
| Swap | Exchange of fixed payments for floating payments |
| Par rate | The fixed rate that makes a new swap worth zero |
| DV01 | P&L change per 1bp move in rates |
| Mark-to-market | Current fair value of an open position |
| Receiver swap | You receive fixed, pay floating (profits when rates fall) |
| Payer swap | You pay fixed, receive floating (profits when rates rise) |
| Basis point (bp) | 0.01% — the standard unit for interest rate moves |
| Convexity | The asymmetry in bond/swap P&L: gains > losses for equal rate moves |
| T+2 settlement | Trades settle (cash and securities change hands) 2 business days later |
