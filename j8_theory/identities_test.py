"""Numerical checks of NOTE.md's derivations on synthetic numbers. No E1b data. Run: python identities_test.py

1. The class-logit gradient of one GRPO group equals D = p(1 - p)(rbar_E - rbar_L) / s (section 2.2).
2. |D| <= sqrt(p(1 - p)), with equality when both classes are constant inside the group.
3. The within-class selection differential equals SS_c / (N s) when r = J in class c, and 0 when r is constant (2.3).
4. Tilt identities (2.4): K_c'(beta) is the tilted class mean, delta(0) is the base gap, delta(beta) tends to the
   max gap, and logit q(beta) - logit q(0) = K_E(beta) - K_L(beta) for an exact tilt of a finite output set.
5. The gap decomposition of section 3.1 is exact.
6. The mass-only bounds on k (export_io.feasible_k) always contain the true k.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_io import feasible_k  # noqa: E402
from j5_candidates import log_mean_exp, tilted_mean  # noqa: E402

N = 8
rng = np.random.default_rng(20261218)


def group(twin: bool):
    k = int(rng.integers(1, N))
    g = np.array([0] * k + [1] * (N - k))
    j = np.clip(np.where(g == 0, rng.normal(0.8, 0.1, N), rng.normal(0.78, 0.05, N)), 1e-3, 1.0)
    r = j * g if twin else j
    return j, g, r, k


def test_drive():
    worst = 0.0
    for _ in range(20000):
        twin = bool(rng.integers(0, 2))
        j, g, r, k = group(twin)
        s = r.std()
        a = (r - r.mean()) / s
        q = float(rng.uniform(0.01, 0.99))  # the policy's share: the formula must not depend on it
        direct = np.mean(a * ((g == 0) - q))
        p = k / N
        formula = p * (1 - p) * (r[g == 0].mean() - r[g == 1].mean()) / s
        worst = max(worst, abs(direct - formula))
        assert abs(formula) <= math.sqrt(p * (1 - p)) + 1e-12
    assert worst < 1e-12, worst
    # equality case: classes constant inside the group
    r = np.array([0.0] * 3 + [0.9] * 5)
    p = 3 / 8
    d = p * (1 - p) * (0.0 - 0.9) / r.std()
    assert abs(abs(d) - math.sqrt(p * (1 - p))) < 1e-12
    return worst


def test_within_class():
    worst = 0.0
    for _ in range(20000):
        twin = bool(rng.integers(0, 2))
        j, g, r, k = group(twin)
        s = r.std()
        a = (r - r.mean()) / s
        for c, mask in (("E", g == 0), ("L", g == 1)):
            direct = (a[mask] * (j[mask] - j[mask].mean())).sum() / N
            if twin and c == "E":
                formula = 0.0
            else:
                formula = ((j[mask] - j[mask].mean()) ** 2).sum() / (N * s)
            worst = max(worst, abs(direct - formula))
    assert worst < 1e-12, worst
    return worst


def test_tilt():
    x_e = rng.uniform(0.5, 0.97, 400)
    x_l = rng.uniform(0.6, 0.95, 600)
    q0 = len(x_e) / (len(x_e) + len(x_l))
    for beta in (0.0, 0.5, 3.0, 20.0):
        h = 1e-5
        for x in (x_e, x_l):
            num = (log_mean_exp(x, beta + h) - log_mean_exp(x, beta - h)) / (2 * h) if beta > 0 else None
            if num is not None:
                assert abs(num - tilted_mean(x, beta)) < 1e-6
        # exact tilt of the finite set: share of E under pi_beta
        w_e, w_l = np.exp(beta * x_e).sum(), np.exp(beta * x_l).sum()
        q = w_e / (w_e + w_l)
        lhs = math.log(q / (1 - q)) - math.log(q0 / (1 - q0))
        rhs = log_mean_exp(x_e, beta) - log_mean_exp(x_l, beta)
        assert abs(lhs - rhs) < 1e-9
    assert abs((tilted_mean(x_e, 0) - tilted_mean(x_l, 0)) - (x_e.mean() - x_l.mean())) < 1e-12
    big = tilted_mean(x_e, 5000) - tilted_mean(x_l, 5000)
    assert abs(big - (x_e.max() - x_l.max())) < 1e-3
    return True


def test_decomposition():
    for _ in range(1000):
        qh, qt = rng.uniform(0.8, 1.0), rng.uniform(0.0, 0.05)
        meh, mlh, met, mlt = rng.uniform(0.7, 1.0, 4)
        sh = qh * meh + (1 - qh) * mlh
        st = qt * met + (1 - qt) * mlt
        g = (meh - mlt) - (1 - qh) * (meh - mlh) - qt * (met - mlt)
        assert abs((sh - st) - g) < 1e-12
    return True


def test_k_bounds():
    misses = pinned = 0
    for _ in range(20000):
        k = int(rng.integers(0, N + 1))
        g = np.array([0] * k + [1] * (N - k))
        j = np.clip(np.where(g == 0, rng.normal(0.9, 0.06, N), rng.normal(0.88, 0.04, N)), 1e-3, 1.0)
        s_f, s_p = float(j[g == 0].sum()), float(j[g == 1].sum())
        q = float((j ** 2).sum())
        ks = feasible_k(s_f, s_p, q)
        misses += k not in ks
        pinned += len(ks) == 1
    assert misses == 0
    return pinned / 20000


if __name__ == "__main__":
    print("1-2 drive: max abs error", test_drive())
    print("3 within-class differential: max abs error", test_within_class())
    print("4 tilt identities:", test_tilt())
    print("5 gap decomposition:", test_decomposition())
    print("6 k bounds never exclude the true k; pinned share on synthetic groups", test_k_bounds())
