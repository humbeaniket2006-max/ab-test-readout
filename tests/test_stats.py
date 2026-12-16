import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from statsmodels.stats.proportion import proportions_ztest

from stats import holm_adjust, minimum_detectable_effect, srm_check, two_proportion_test


def test_z_matches_statsmodels():
    r = two_proportion_test(x_c=420, n_c=23524, x_t=14423, n_t=564577)
    z, p = proportions_ztest([14423, 420], [564577, 23524])
    assert math.isclose(r.z, z, rel_tol=1e-9)
    assert math.isclose(r.p_value, p, rel_tol=1e-6)


def test_ci_contains_point_estimate():
    r = two_proportion_test(100, 5000, 130, 5000)
    assert r.abs_ci[0] < r.abs_diff < r.abs_ci[1]
    assert r.rel_ci[0] < r.rel_lift < r.rel_ci[1]


def test_no_effect_is_not_significant():
    r = two_proportion_test(100, 5000, 100, 5000)
    assert r.p_value > 0.99 and r.abs_ci[0] < 0 < r.abs_ci[1]


def test_srm_flags_bad_split():
    _, p_ok = srm_check(5000, 5000, 0.5)
    _, p_bad = srm_check(4800, 5200, 0.5)
    assert p_ok > 0.5 and p_bad < 0.001


def test_mde_shrinks_with_sample():
    assert minimum_detectable_effect(0.02, 1000, 1000) > minimum_detectable_effect(0.02, 10000, 10000)


def test_holm():
    assert holm_adjust([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]
