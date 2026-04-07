"""
Vanilla interest rate swap pricing.

A fixed-for-floating swap exchanges:
  - Fixed leg:    pays coupon c * N * dt at each scheduled payment date
  - Floating leg: pays the prevailing market rate * N * dt each period

Key insight — the floating leg can be replicated by two zero-coupon bonds:
  borrow $1 today, invest at the floating rate each period, repay at maturity.
  So its PV is simply:

    PV(float) = N * (D(T_start) - D(T_end))

For a swap starting today D(T_start) = D(0) = 1, so:

    PV(float) = N * (1 - D(T))

Fixed leg PV:

    PV(fixed) = N * c * A(T)

where A(T) = sum of discount factors at each payment date * dt  (the annuity).

Net PV for the receiver of fixed:

    PV = N * ( c * A(T) - (1 - D(T)) )

Par swap rate — the coupon that makes PV = 0 at inception:

    c_par = (1 - D(T)) / A(T)

This is exactly how swap rates are quoted in the market.
"""

import numpy as np
from .discount_curve import DiscountCurve


def annuity(
    curve:    DiscountCurve,
    maturity: float,
    freq:     int = 1,
) -> float:
    """
    Present value of an annuity that pays $1/year at coupon frequency freq.

        A = sum_{i=1}^{n} D(t_i) * dt

    Parameters
    ----------
    curve    : discount curve
    maturity : final payment in years
    freq     : payments per year (1=annual, 2=semi-annual, 4=quarterly)
    """
    dt            = 1.0 / freq
    payment_times = np.arange(dt, maturity + 1e-9, dt)
    return float(sum(curve.discount(t) * dt for t in payment_times))


def par_swap_rate(
    curve:    DiscountCurve,
    maturity: float,
    freq:     int = 1,
) -> float:
    """
    Par swap rate: the fixed coupon that gives a new swap zero PV.

        c_par = (1 - D(T)) / A(T)

    Parameters
    ----------
    curve    : discount curve
    maturity : swap maturity in years
    freq     : coupon frequency (payments per year)

    Returns
    -------
    float : par rate (e.g. 0.048 means 4.80%)
    """
    A   = annuity(curve, maturity, freq)
    D_T = curve.discount(maturity)
    return (1.0 - D_T) / A


def pv_swap(
    curve:         DiscountCurve,
    maturity:      float,
    fixed_rate:    float,
    notional:      float = 1_000_000.0,
    freq:          int   = 1,
    receive_fixed: bool  = True,
) -> float:
    """
    Mark-to-market value of an existing swap.

    If rates have moved since inception the fixed and floating legs are no
    longer equal, so the swap has a non-zero PV.

    Parameters
    ----------
    curve         : current discount curve (may differ from the inception curve)
    maturity      : remaining maturity in years
    fixed_rate    : agreed coupon rate locked in at inception
    notional      : face value
    freq          : coupon frequency (payments per year)
    receive_fixed : True  → receive fixed / pay floating  (long rates)
                    False → pay fixed   / receive floating (short rates)

    Returns
    -------
    float : mark-to-market PV in the same currency as notional
            Positive means the swap has value to you.
    """
    A   = annuity(curve, maturity, freq)
    D_T = curve.discount(maturity)

    pv = notional * (fixed_rate * A - (1.0 - D_T))
    return pv if receive_fixed else -pv
