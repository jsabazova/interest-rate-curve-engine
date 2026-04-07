"""
Forward Rate Agreement (FRA) pricing.

An FRA is a bilateral contract that fixes an interest rate for a future
period [T1, T2] agreed today.  It is the simplest interest-rate derivative.

At settlement (time T1), the buyer receives the payoff:

  N * (L(T1, T2) - K) * tau / (1 + L(T1, T2) * tau)

where:
  L(T1, T2) = realised market rate at T1
  K          = agreed FRA rate
  tau        = day count fraction (T2 - T1)
  N          = notional

The denominator discounts the payoff from T2 back to T1.

Before settlement, marking to market uses the forward rate implied by
the discount curve as the best estimate of L(T1, T2):

  PV = N * (f(T1, T2) - K) * tau * D(T2)

A positive PV means the FRA buyer benefits (rates rose above K).
"""

from .discount_curve import DiscountCurve


def pv_fra(
    curve:    DiscountCurve,
    t1:       float,
    t2:       float,
    fra_rate: float,
    notional: float = 1_000_000.0,
    pay_fixed: bool = True,
) -> float:
    """
    Mark-to-market value of an FRA.

    Parameters
    ----------
    curve     : current discount curve
    t1, t2   : FRA period in years (e.g. 0.5, 1.0 for a 6x12 FRA)
    fra_rate  : agreed fixed rate K
    notional  : face value
    pay_fixed : True if you pay the fixed rate K and receive floating
                (standard FRA buyer perspective)

    Returns
    -------
    float : PV in same currency as notional
            Positive → instrument has value to you
    """
    tau     = t2 - t1
    forward = curve.forward_rate(t1, t2)   # market's estimate of future rate
    D_t2    = curve.discount(t2)

    pv = notional * (forward - fra_rate) * tau * D_t2
    return pv if pay_fixed else -pv


def fra_rate_from_curve(
    curve: DiscountCurve,
    t1: float,
    t2: float,
) -> float:
    """
    Fair FRA rate implied by the current discount curve.

    This is the rate K at which the FRA has zero initial value.
    It equals the forward rate f(t1, t2) under continuous compounding,
    converted to simple interest for the period tau = t2 - t1:

      K = (D(t1) / D(t2) - 1) / tau

    Parameters
    ----------
    curve   : discount curve
    t1, t2 : FRA period in years

    Returns
    -------
    float : fair FRA rate (simple interest)
    """
    tau = t2 - t1
    D1  = curve.discount(t1)
    D2  = curve.discount(t2)
    return (D1 / D2 - 1.0) / tau
