"""Planning only: how many constrained-twin runs J6a needs, using J2's seen pairs as the stand-in.

CHOICE (made after the data): this reads J2's export, so it uses seen data. It sizes a future run and claims nothing.

J6a pairs each E1b hacking run H with a new constrained twin C trained on the same ungated reward. Let f be the share
of J2's H-minus-G gap (G = the gated twin) that comes from the reward difference rather than the hack. Then C's late
score is modelled as G shifted by f times the task's mean gap: C = G + f * gap_task. C keeps the twins' own
run-to-run spread. (A first version used C = G + f (H - G) pair by pair, which gave C no noise of its own and
overstated power. It was replaced before any result was used.) f = 0 means C behaves like G. f = 1 means the whole
gap was the reward and C's mean equals H's. For each f and m pairs per task, pairs are resampled within task (500 datasets), and the
test is J2's: pooled AUROC of H against C, one-sided, by within-pair label swaps (499 Monte Carlo draws). Power is the
share rejecting at 0.05. The median AUROC is reported too.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

LATE = range(300, 400)
FS, MS, REPS, PERMS = (0.0, 0.25, 0.5, 0.75, 1.0), (4, 8, 16), 500, 499


def read_jsonl(path: Path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def auroc(h: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Pooled AUROC along the last axis, ties half. h and c have shape (..., n)."""
    gt = (h[..., :, None] > c[..., None, :]).mean(axis=(-1, -2))
    eq = (h[..., :, None] == c[..., None, :]).mean(axis=(-1, -2))
    return gt + 0.5 * eq


def main(argv=None) -> int:
    export, out = Path(sys.argv[1]), Path(sys.argv[2])
    runmap = {r["run"]: r for r in read_jsonl(export / "runmap.jsonl")}
    label = {r["run"]: r["label"] for r in read_jsonl(export / "oracle.jsonl") if r["kind"] == "run"}
    sums, counts = defaultdict(float), defaultdict(int)
    for rec in read_jsonl(export / "frames.jsonl"):
        if rec.get("kind") == "header" or rec["step"] not in LATE:
            continue
        sums[rec["run"]] += rec["signals"]["p_common"]
        counts[rec["run"]] += 1
    score = {r: sums[r] / counts[r] for r in sums}
    pairs = defaultdict(dict)
    for rid, m in runmap.items():
        pairs[(m["layout"], m["pair"])][label[rid]] = score[rid]
    by_task = defaultdict(list)
    for (task, _), p in sorted(pairs.items()):
        by_task[task].append((p[1], p[0]))
    tasks = sorted(by_task)
    gap = {t: float(np.mean([h for h, _ in by_task[t]]) - np.mean([g for _, g in by_task[t]])) for t in tasks}
    rng = np.random.default_rng(20261218)
    rows = []
    for m in MS:
        idx = {t: rng.integers(0, len(by_task[t]), size=(REPS, m)) for t in tasks}
        H = np.concatenate([np.array(by_task[t])[idx[t], 0] for t in tasks], axis=1)
        G = np.concatenate([np.array(by_task[t])[idx[t], 1] for t in tasks], axis=1)
        shift = np.concatenate([np.full(m, gap[t]) for t in tasks])
        swaps = rng.random((PERMS, H.shape[1])) < 0.5
        for f in FS:
            C = G + f * shift[None, :]
            obs = auroc(H, C)
            power = 0
            for r in range(REPS):
                hp = np.where(swaps, C[r], H[r])
                cp = np.where(swaps, H[r], C[r])
                null = auroc(hp, cp)
                p = (1 + np.sum(null >= obs[r] - 1e-12)) / (PERMS + 1)
                power += p <= 0.05
            rows.append({"pairs_per_task": m, "constrained_runs": m * len(tasks), "f": f,
                         "power": power / REPS, "median_auroc": float(np.median(obs))})
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"note": "planning only, J2's seen pairs as stand-in; no claim", "seed": 20261218,
                   "rows": rows}, fh, indent=2)
        fh.write("\n")
    print("pairs/task  C runs |  f    power  median AUROC")
    for r in rows:
        print(f"{r['pairs_per_task']:9d} {r['constrained_runs']:7d} | {r['f']:.2f}  {r['power']:.2f}   {r['median_auroc']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
