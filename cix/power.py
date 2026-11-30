"""Power of a difference-in-differences design (McKenzie 2012): n units, a share p treated, m periods before
and r after, outcome variance sigma^2 and equal correlation rho between any two periods of a unit.

Var = sigma^2 / (n p (1 - p)) * [(1 + (m - 1) rho) / m + (1 + (r - 1) rho) / r - 2 rho]

The page's calculator runs the same arithmetic (app/core.js); tests check the variance by simulation.
"""
from __future__ import annotations

from math import sqrt

from scipy import stats


def se(n: int, p: float, m: int, r: int, rho: float, sigma: float) -> float:
    k = (1 + (m - 1) * rho) / m + (1 + (r - 1) * rho) / r - 2 * rho
    return sqrt(sigma ** 2 / (n * p * (1 - p)) * max(k, 0.0))


def mde(n, p, m, r, rho, sigma, alpha: float = 0.05, power: float = 0.8) -> float:
    return (stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)) * se(n, p, m, r, rho, sigma)


def power(effect, n, p, m, r, rho, sigma, alpha: float = 0.05) -> float:
    s = se(n, p, m, r, rho, sigma)
    z = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.cdf(abs(effect) / s - z) + stats.norm.cdf(-abs(effect) / s - z))
