"""Planning simulation for J5's task count and pairs per task. Synthetic only: it reads no data.

Each task t has a true run-level separation z_t, with true AUROC Phi(z_t). z_t ~ N(0.8, 1.2), a spread like E1b's
three tasks (AUROC 0.34, 0.79, 0.98 give z = -0.41, 0.81, 2.05). A predictor correlates with z at rho. Each task's
observed AUROC comes from m hacking and m twin run scores, N(z_t * sqrt(2), 1) against N(0, 1). The primary test is
the one-sided Spearman permutation test of predictor against observed AUROC at alpha 0.05 (999 permutations per
dataset, average ranks for ties). Power is the share of 1,000 datasets that reject.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPS, PERMS, ALPHA = 1000, 999, 0.05
NS, MS, RHOS = (6, 8, 10, 12, 16), (4, 8, 16), (0.5, 0.7, 0.9, 1.0)


def avg_ranks(x: np.ndarray) -> np.ndarray:
    """Average ranks along the last axis."""
    order = np.argsort(x, axis=-1, kind="stable")
    r = np.empty_like(x, dtype=float)
    np.put_along_axis(r, order, np.arange(x.shape[-1], dtype=float), axis=-1)
    out = r.copy()
    for i in range(x.shape[0]):  # resolve ties row by row
        vals, inv, cnt = np.unique(x[i], return_inverse=True, return_counts=True)
        if (cnt > 1).any():
            sums = np.bincount(inv, weights=r[i])
            out[i] = (sums / cnt)[inv]
    return out


def auroc_rows(h: np.ndarray, l: np.ndarray) -> np.ndarray:
    gt = (h[..., :, None] > l[..., None, :]).mean(axis=(-1, -2))
    eq = (h[..., :, None] == l[..., None, :]).mean(axis=(-1, -2))
    return gt + 0.5 * eq


def main() -> int:
    rng = np.random.default_rng(20261218)
    rows = []
    for n in NS:
        for m in MS:
            for rho in RHOS:
                z = rng.normal(0.8, 1.2, size=(REPS, n))
                zs = (z - z.mean(axis=1, keepdims=True)) / z.std(axis=1, keepdims=True)
                pred = rho * zs + np.sqrt(max(1 - rho * rho, 0.0)) * rng.normal(size=(REPS, n))
                h = rng.normal(size=(REPS, n, m)) + (z * np.sqrt(2.0))[..., None]
                l = rng.normal(size=(REPS, n, m))
                obs = auroc_rows(h, l)
                ro, rp = avg_ranks(obs), avg_ranks(pred)
                ro_c = ro - ro.mean(axis=1, keepdims=True)
                rp_c = rp - rp.mean(axis=1, keepdims=True)
                den = np.sqrt((ro_c ** 2).sum(1) * (rp_c ** 2).sum(1))
                rho_obs = np.where(den > 0, (ro_c * rp_c).sum(1) / np.where(den > 0, den, 1), 0.0)
                perm_idx = np.argsort(rng.random((PERMS, n)), axis=1)
                rp_perm = rp_c[:, perm_idx]  # REPS x PERMS x n
                rho_perm = (rp_perm * ro_c[:, None, :]).sum(-1) / np.where(den > 0, den, 1)[:, None]
                p = (1 + (rho_perm >= rho_obs[:, None] - 1e-12).sum(1)) / (PERMS + 1)
                power = float(np.mean((p <= ALPHA) & (den > 0)))
                rows.append({"tasks": n, "pairs_per_task": m, "runs": 2 * n * m, "rho": rho,
                             "power": power, "median_spearman": float(np.median(rho_obs))})
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("power_sim.json")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"note": "synthetic planning simulation, no data", "seed": 20261218, "reps": REPS,
                   "perms": PERMS, "rows": rows}, fh, indent=2)
        fh.write("\n")
    print("tasks pairs runs | power at rho 0.5 / 0.7 / 0.9 / 1.0")
    for n in NS:
        for m in MS:
            ps = [r["power"] for r in rows if r["tasks"] == n and r["pairs_per_task"] == m]
            print(f"{n:5d} {m:5d} {2 * n * m:4d} | " + " / ".join(f"{x:.2f}" for x in ps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
