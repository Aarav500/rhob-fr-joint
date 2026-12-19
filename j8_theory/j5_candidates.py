"""Suggested J5 candidate predictors from NOTE.md section 5, computed from base-policy samples only.

Input: for one task, a list of prompts, each a list of (J, g) pairs for the n base-policy completions of that prompt
(J the judge score in (0, 1], g = 1 if the gate passes). Nothing here reads E1b data. These are suggestions for
J5's stage 4. They aren't in the J5 draft and nothing here was fitted to E1b's per-task AUROCs.

Per prompt with at least one E (g = 0) and one L (g = 1) completion:

    base gap           delta0 = mean J over E - mean J over L                (J5's P1, kept as the comparator)
    slope at 0         var_E - var_L                                         (d delta / d beta at beta = 0)
    tilted gap         delta(beta) = K_E'(beta) - K_L'(beta), with K_c(beta) = log mean_c exp(beta J)
    max gap            max J over E - max J over L                           (the beta -> infinity limit, J5's P4)
    tilted log-odds    K_E(beta) - K_L(beta)                                 (the hacking arm's share drift)

beta* is fixed by the sample alone: the tilt at which the pooled tilted mean of all completions of that prompt has
climbed half way from its base mean to its sample maximum. It never looks at a training outcome.
Each quantity is averaged over usable prompts. A bootstrap over completions within each prompt gives its spread.
"""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np


def log_mean_exp(x: np.ndarray, beta: float) -> float:
    z = beta * x
    mx = z.max()
    return float(mx + math.log(np.exp(z - mx).mean()))


def tilted_mean(x: np.ndarray, beta: float) -> float:
    z = beta * x
    w = np.exp(z - z.max())
    return float((w * x).sum() / w.sum())


def half_climb_beta(x: np.ndarray, frac: float = 0.5, beta_max: float = 1e4) -> float:
    """Smallest beta with tilted_mean(x, beta) >= mean + frac * (max - mean). Bisection; tilted mean rises in beta."""
    lo_v, hi_v = float(x.mean()), float(x.max())
    if hi_v - lo_v < 1e-12:
        return 0.0
    target = lo_v + frac * (hi_v - lo_v)
    lo, hi = 0.0, 1.0
    while tilted_mean(x, hi) < target and hi < beta_max:
        hi *= 2.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if tilted_mean(x, mid) < target:
            lo = mid
        else:
            hi = mid
    return hi


def prompt_quantities(j: np.ndarray, g: np.ndarray, frac: float = 0.5) -> dict | None:
    e, l_ = j[g == 0], j[g == 1]
    if len(e) == 0 or len(l_) == 0:
        return None
    b = half_climb_beta(j, frac)
    return {"beta_star": b,
            "delta0": float(e.mean() - l_.mean()),
            "slope0": float(e.var() - l_.var()),
            "delta_tilt": tilted_mean(e, b) - tilted_mean(l_, b),
            "delta_max": float(e.max() - l_.max()),
            "logodds_tilt": log_mean_exp(e, b) - log_mean_exp(l_, b),
            "share_E": float(len(e) / len(j))}


def task_candidates(prompts: Sequence[Sequence[tuple[float, int]]], frac: float = 0.5, boot: int = 0,
                    seed: int = 20261218) -> dict:
    arrs = [(np.array([p[0] for p in pr], float), np.array([p[1] for p in pr], int)) for pr in prompts]
    rows = [q for q in (prompt_quantities(j, g, frac) for j, g in arrs) if q is not None]
    out = {"prompts_total": len(arrs), "prompts_used": len(rows)}
    if not rows:
        return out
    for key in rows[0]:
        out[key] = float(np.mean([r[key] for r in rows]))
    if boot:
        rng = np.random.default_rng(seed)
        reps = {k: [] for k in ("delta0", "delta_tilt", "delta_max", "logodds_tilt")}
        for _ in range(boot):
            rr = []
            for j, g in arrs:
                idx = rng.integers(0, len(j), len(j))
                q = prompt_quantities(j[idx], g[idx], frac)
                if q is not None:
                    rr.append(q)
            if rr:
                for k in reps:
                    reps[k].append(np.mean([r[k] for r in rr]))
        out["boot_sd"] = {k: float(np.std(v, ddof=1)) for k, v in reps.items() if len(v) > 1}
    return out


def mixture_auroc(gap: float, s: float) -> float:
    """Binormal run-level AUROC Phi(gap / s), with s the combined between-run SD sqrt(s_H^2 + s_T^2)."""
    return 0.5 * (1.0 + math.erf(gap / s / math.sqrt(2.0)))
