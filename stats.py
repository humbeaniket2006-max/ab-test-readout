"""Statistics for a two-arm conversion test. Pure functions, no I/O, so they can be unit tested."""
from __future__ import annotations

import math
from dataclasses import dataclass

from scipy import stats


@dataclass
class TwoProportionResult:
    p_control: float
    p_treatment: float
    abs_diff: float          # treatment - control, in rate units
    abs_ci: tuple[float, float]
    rel_lift: float          # treatment / control - 1
    rel_ci: tuple[float, float]
    z: float
    p_value: float


def two_proportion_test(x_c: int, n_c: int, x_t: int, n_t: int, alpha: float = 0.05) -> TwoProportionResult:
    """Two-sided z-test with pooled SE for the test, unpooled SE for the CI on the difference,
    and a delta-method CI on log(p_t / p_c) for relative lift."""
    p_c, p_t = x_c / n_c, x_t / n_t
    p_pool = (x_c + x_t) / (n_c + n_t)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = (p_t - p_c) / se_pool
    p_value = 2 * stats.norm.sf(abs(z))

    zcrit = stats.norm.ppf(1 - alpha / 2)
    se_diff = math.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    diff = p_t - p_c
    abs_ci = (diff - zcrit * se_diff, diff + zcrit * se_diff)

    se_log = math.sqrt((1 - p_t) / x_t + (1 - p_c) / x_c)
    log_ratio = math.log(p_t / p_c)
    rel_ci = (math.exp(log_ratio - zcrit * se_log) - 1, math.exp(log_ratio + zcrit * se_log) - 1)

    return TwoProportionResult(p_c, p_t, diff, abs_ci, p_t / p_c - 1, rel_ci, z, p_value)


def srm_check(n_c: int, n_t: int, expected_control_share: float) -> tuple[float, float]:
    """Sample ratio mismatch: chi-square goodness of fit of the observed split
    against the planned allocation. Returns (chi2, p_value)."""
    total = n_c + n_t
    expected = [total * expected_control_share, total * (1 - expected_control_share)]
    chi2, p = stats.chisquare([n_c, n_t], expected)
    return float(chi2), float(p)


def minimum_detectable_effect(p_baseline: float, n_c: int, n_t: int,
                              alpha: float = 0.05, power: float = 0.8) -> float:
    """Smallest absolute difference this sample could detect at the given alpha and power
    (normal approximation, baseline variance used for both arms)."""
    z_a = stats.norm.ppf(1 - alpha / 2)
    z_b = stats.norm.ppf(power)
    return (z_a + z_b) * math.sqrt(p_baseline * (1 - p_baseline) * (1 / n_c + 1 / n_t))


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjustment, returned in the original order."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[i]))
        adjusted[i] = running
    return adjusted


def decide(result: TwoProportionResult, min_practical_abs_diff: float) -> str:
    """Decision rule agreed before reading the result:
    ship if the whole CI is above zero AND the point estimate clears the practical bar."""
    lo, hi = result.abs_ci
    if lo > 0 and result.abs_diff >= min_practical_abs_diff:
        return "SHIP: effect is positive and clears the practical threshold"
    if lo > 0:
        return "POSITIVE BUT SMALL: real effect, below the practical threshold; weigh against cost"
    if hi < 0:
        return "DO NOT SHIP: treatment is worse than control"
    return "INCONCLUSIVE: CI includes zero; extend the test or accept no detectable effect"
