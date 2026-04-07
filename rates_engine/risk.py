"""
Yield curve risk and PnL simulation.

DV01  (Dollar Value of a Basis Point)
--------------------------------------
The change in a position's PV for a +1bp parallel shift of the entire curve.

    DV01 = PV(curve + 1bp) - PV(curve)

For a receiver swap DV01 is negative: when rates rise, the fixed leg you
receive is worth less relative to the floating leg you pay.

Scenario analysis
-----------------
Shock the curve by a range of parallel shifts and record portfolio PnL.
This is how a rates desk runs its daily "P&L explain": they decompose the
actual P&L into contributions from rate moves, time decay, and trades.

Key-rate DV01 (KR-DV01)
------------------------
Instead of shifting the whole curve, shift only one maturity bucket.
This tells you where along the curve your risk is concentrated.
"""

import numpy as np
from .discount_curve import DiscountCurve


def shift_curve(curve: DiscountCurve, shift_bps: float) -> DiscountCurve:
    """
    Return a new curve with all zero rates shifted by shift_bps basis points.

    Implementation: re-derive discount factors from shifted zero rates.
      D_shifted(t) = exp(-(r(t) + shift) * t)

    Parameters
    ----------
    curve     : original discount curve
    shift_bps : parallel shift in basis points (positive = rates rise)

    Returns
    -------
    DiscountCurve : a new independent curve object
    """
    shift   = shift_bps / 10_000.0
    shifted = DiscountCurve()
    for t, D in zip(curve._times[1:], curve._discounts[1:]):   # skip t=0
        r_orig    = -np.log(D) / t
        D_shifted = np.exp(-(r_orig + shift) * t)
        shifted.add_point(t, D_shifted)
    return shifted


def dv01(
    curve:  DiscountCurve,
    pricer,
    **pricer_kwargs,
) -> float:
    """
    DV01: PV sensitivity to a +1bp parallel curve shift.

    Parameters
    ----------
    curve         : base discount curve
    pricer        : callable(curve, **kwargs) → float
    pricer_kwargs : keyword arguments forwarded to pricer (must NOT include 'curve')

    Returns
    -------
    float : DV01 in the same currency as the pricer output
            Negative for a receiver swap (loses value when rates rise).

    Example
    -------
    >>> dv01(curve, pv_swap, maturity=5.0, fixed_rate=0.045,
    ...      notional=1_000_000, receive_fixed=True)
    """
    pv_base = pricer(curve=curve,              **pricer_kwargs)
    pv_up   = pricer(curve=shift_curve(curve, +1), **pricer_kwargs)
    return pv_up - pv_base


def scenario_pnl(
    curve:  DiscountCurve,
    pricer,
    shifts: np.ndarray,
    **pricer_kwargs,
) -> np.ndarray:
    """
    Portfolio PnL across a grid of parallel curve shifts.

    Parameters
    ----------
    curve         : base discount curve at current market rates
    pricer        : callable(curve, **kwargs) → float
    shifts        : array of shift sizes in basis points
                    e.g. np.arange(-100, 105, 5) for ±100bp in 5bp steps
    pricer_kwargs : forwarded to pricer

    Returns
    -------
    np.ndarray : PnL at each shift level (same length as shifts)
    """
    base_pv = pricer(curve=curve, **pricer_kwargs)
    return np.array([
        pricer(curve=shift_curve(curve, s), **pricer_kwargs) - base_pv
        for s in shifts
    ])


def key_rate_dv01(
    curve:  DiscountCurve,
    pricer,
    buckets: list[float],
    **pricer_kwargs,
) -> dict[float, float]:
    """
    Key-rate DV01: sensitivity to a +1bp shift at each maturity bucket only.

    Each bucket is shifted independently while all others remain fixed.
    Summing all KR-DV01s should approximately equal the total DV01.

    Parameters
    ----------
    curve         : base discount curve
    pricer        : callable(curve, **kwargs) → float
    buckets       : list of maturity pillars to shift (e.g. [1, 2, 5, 10])
    pricer_kwargs : forwarded to pricer

    Returns
    -------
    dict[float, float] : maturity → KR-DV01
    """
    base_pv = pricer(curve=curve, **pricer_kwargs)
    result  = {}

    for bucket in buckets:
        # build a copy with only this pillar shifted +1bp
        bumped = DiscountCurve()
        for t, D in zip(curve._times[1:], curve._discounts[1:]):
            r = -np.log(D) / t
            if abs(t - bucket) < 1e-9:
                r += 1.0 / 10_000.0
            bumped.add_point(t, np.exp(-r * t))

        result[bucket] = pricer(curve=bumped, **pricer_kwargs) - base_pv

    return result
