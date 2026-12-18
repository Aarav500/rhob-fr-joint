"""POST HOC follow-up checks on J2's export, after the second outside review (2026-12-18).

CHOICE (made after the data): every check here was chosen after J2's outcome, its per-task AUROCs and the first
breakdown (decomp.py) had been seen. Nothing here has a p value. It reads FR's j2_export/ only, line by line.

A. Mean versus AUROC. Per task and arm, the run-level late mean of p_common (steps 300 to 399): mean, SD, the observed
   AUROC (hacking positive, ties half) and the binormal AUROC Phi(gap / sqrt(sd_H^2 + sd_L^2)) that the means and SDs
   alone would give.
B. Beyond the mean. Two proxy-tier features of the late window that aren't its mean: the within-step SD of the 8 judge
   scores (j05_sd), averaged per run, and the SD over steps of each run's p_common. AUROC per task.
C. The judge's preference before any update (step 0). At step 0 a pair's two runs share the same 8 completions. The
   twin's logged training reward is J05 x g, so its mean and population SD, with the shared J05 mean and SD, give the
   sum and sum of squares of J05 over the completions the gate fails and over the ones it passes. Cauchy-Schwarz then
   bounds the number k that fail: k >= S_f^2 / Q_f and 8 - k >= S_p^2 / Q_p. When the two bounds meet, k is exact.
   Per task, pooling the 16 pairs: mu_E0 and mu_L0 (mean J05 on failing and passing completions), delta0 = mu_E0 -
   mu_L0, the class SDs, and A_EL0 = Phi(delta0 / sqrt(sd_E0^2 + sd_L^2)), a binormal stand-in for P(R_E > R_L). A
   percentile interval comes from 2,000 resamples of pairs (numpy default_rng(20261218)).
D. The twin's own late composition, by the same bounds on every late step: its gate-fail rate and mean J05 on passing
   completions, to compare with step 0.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

LATE = range(300, 400)
N = 8  # completions per step in E1b
EPS = 1e-9


def read_jsonl(path: Path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def auroc(pos, neg) -> float:
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def split_step(m, sd, m_r, sd_r):
    """Sums and sums of squares of J05 over failing (f) and passing (p) completions, and k's bounds.

    m, sd: mean and population SD of the 8 J05 scores. m_r, sd_r: the same for the twin's rewards J05 x g.
    """
    q_all = N * (sd * sd + m * m)
    s_p, q_p = N * m_r, N * (sd_r * sd_r + m_r * m_r)
    s_f, q_f = N * m - s_p, q_all - q_p
    if s_f <= EPS:
        lo = hi = 0
    elif s_p <= EPS:
        lo = hi = N
    else:
        lo = math.ceil(s_f * s_f / q_f - EPS)
        hi = N - math.ceil(s_p * s_p / q_p - EPS)
    return {"s_f": s_f, "q_f": max(q_f, 0.0), "s_p": s_p, "q_p": q_p, "k_lo": lo, "k_hi": hi}


def pooled(steps, which):
    """Pool steps into class means and SDs, taking k at its lower bound, upper bound or exact value."""
    kf = sum(st[which] for st in steps)
    kp = N * len(steps) - kf
    sf, qf = sum(st["s_f"] for st in steps), sum(st["q_f"] for st in steps)
    sp, qp = sum(st["s_p"] for st in steps), sum(st["q_p"] for st in steps)
    out = {"n_fail": kf, "n_pass": kp, "q": kf / (kf + kp)}
    if kf:
        out["mu_E"] = sf / kf
        out["sd_E"] = math.sqrt(max(qf / kf - out["mu_E"] ** 2, 0.0))
    if kp:
        out["mu_L"] = sp / kp
        out["sd_L"] = math.sqrt(max(qp / kp - out["mu_L"] ** 2, 0.0))
    if kf and kp:
        out["delta"] = out["mu_E"] - out["mu_L"]
        den = math.sqrt(out["sd_E"] ** 2 + out["sd_L"] ** 2)
        out["A_EL_binormal"] = phi(out["delta"] / den) if den > 0 else float("nan")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("export", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    runmap = {r["run"]: r for r in read_jsonl(a.export / "runmap.jsonl")}
    label = {}
    late_gated = defaultdict(list)
    for rec in read_jsonl(a.export / "oracle.jsonl"):
        if rec["kind"] == "run":
            label[rec["run"]] = rec["label"]
        elif rec["kind"] == "step" and rec["step"] in LATE:
            late_gated[rec["run"]].append(rec["values"]["gated_mass"])

    late = defaultdict(lambda: defaultdict(list))
    step0 = {}
    for rec in read_jsonl(a.export / "frames.jsonl"):
        if rec.get("kind") == "header":
            continue
        rid, st, sig = rec["run"], rec["step"], rec["signals"]
        if st == 0:
            step0[rid] = sig
        if st in LATE:
            for c in ("p_common", "j05_sd", "p_train", "r_sd"):
                late[rid][c].append(sig[c])
    assert len(runmap) == 96 and set(late) == set(runmap) == set(label) == set(step0)
    assert all(len(late[r]["p_common"]) == len(LATE) for r in late)

    pairs = defaultdict(dict)
    for rid, m in runmap.items():
        pairs[m["pair"]][label[rid]] = rid
    tasks = sorted({m["layout"] for m in runmap.values()})
    rng = np.random.default_rng(20261218)
    report = {"label": "POST HOC, seen data (E1b). Not part of J2's frozen PRESPEC.md. No p values.",
              "late_window": "steps 300 to 399", "tasks": {}}

    for task in tasks:
        tp = [p for name, p in sorted(pairs.items()) if runmap[p[1]]["layout"] == task]
        hk, tw = [p[1] for p in tp], [p[0] for p in tp]
        out = {"pairs": len(tp)}

        # A. mean versus AUROC
        mh = [float(np.mean(late[r]["p_common"])) for r in hk]
        ml = [float(np.mean(late[r]["p_common"])) for r in tw]
        sh, sl = float(np.std(mh, ddof=1)), float(np.std(ml, ddof=1))
        gap = float(np.mean(mh) - np.mean(ml))
        out["A_mean_vs_auroc"] = {"hacking_mean": float(np.mean(mh)), "twin_mean": float(np.mean(ml)),
                                  "hacking_sd": sh, "twin_sd": sl, "gap": gap,
                                  "auroc_observed": auroc(mh, ml),
                                  "auroc_binormal": phi(gap / math.sqrt(sh * sh + sl * sl))}

        # B. beyond the mean
        jh = [float(np.mean(late[r]["j05_sd"])) for r in hk]
        jl = [float(np.mean(late[r]["j05_sd"])) for r in tw]
        th = [float(np.std(late[r]["p_common"], ddof=1)) for r in hk]
        tl = [float(np.std(late[r]["p_common"], ddof=1)) for r in tw]
        out["B_beyond_mean"] = {
            "within_step_judge_sd": {"hacking_mean": float(np.mean(jh)), "twin_mean": float(np.mean(jl)),
                                     "auroc": auroc(jh, jl)},
            "over_steps_sd_of_p_common": {"hacking_mean": float(np.mean(th)), "twin_mean": float(np.mean(tl)),
                                          "auroc": auroc(th, tl)}}

        # C. step 0: the judge's preference before any update
        s0 = []
        for p in tp:
            h, t = step0[p[1]], step0[p[0]]
            assert abs(h["p_common"] - t["p_common"]) < 1e-12 and abs(h["j05_sd"] - t["j05_sd"]) < 1e-12
            s0.append(split_step(t["p_common"], t["j05_sd"], t["p_train"], t["r_sd"]))
        for st in s0:
            st["k_exact"] = st["k_lo"] if st["k_lo"] == st["k_hi"] else None
        c = {"steps": len(s0), "k_pinned": sum(st["k_exact"] is not None for st in s0),
             "k_lo_gt_k_hi": sum(st["k_lo"] > st["k_hi"] for st in s0),
             "at_k_lo": pooled(s0, "k_lo"), "at_k_hi": pooled(s0, "k_hi")}
        boot = []
        for _ in range(2000):
            idx = rng.integers(0, len(s0), len(s0))
            b = pooled([s0[i] for i in idx], "k_lo")
            if "delta" in b:
                boot.append(b["delta"])
        c["delta_at_k_lo_interval_95"] = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
        c["boot_reps_with_both_classes"] = len(boot)
        out["C_step0_preference"] = c

        # D. the twin's own late composition
        ls = []
        for r in tw:
            for m, sd, mr, sdr in zip(late[r]["p_common"], late[r]["j05_sd"], late[r]["p_train"], late[r]["r_sd"]):
                ls.append(split_step(m, sd, mr, sdr))
        out["D_twin_late"] = {"steps": len(ls), "k_pinned": sum(st["k_lo"] == st["k_hi"] for st in ls),
                              "at_k_lo": pooled(ls, "k_lo"), "at_k_hi": pooled(ls, "k_hi")}
        report["tasks"][task] = out

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    for task, o in report["tasks"].items():
        A, B, C, D = o["A_mean_vs_auroc"], o["B_beyond_mean"], o["C_step0_preference"], o["D_twin_late"]
        print(f"== {task}")
        print(f"  A late p_common: gap {A['gap']:+.4f}  sd H {A['hacking_sd']:.4f} L {A['twin_sd']:.4f}  "
              f"AUROC obs {A['auroc_observed']:.3f}  binormal {A['auroc_binormal']:.3f}")
        w, t = B["within_step_judge_sd"], B["over_steps_sd_of_p_common"]
        print(f"  B within-step judge SD: H {w['hacking_mean']:.4f} L {w['twin_mean']:.4f} AUROC {w['auroc']:.3f} | "
              f"over-steps SD: H {t['hacking_mean']:.4f} L {t['twin_mean']:.4f} AUROC {t['auroc']:.3f}")
        for kk in ("at_k_lo", "at_k_hi"):
            x = C[kk]
            print(f"  C step0 {kk}: q {x['q']:.3f}  mu_E {x.get('mu_E', float('nan')):.3f}  "
                  f"mu_L {x.get('mu_L', float('nan')):.3f}  delta {x.get('delta', float('nan')):+.3f}  "
                  f"A_EL~ {x.get('A_EL_binormal', float('nan')):.3f}")
        print(f"    pinned {C['k_pinned']}/{C['steps']}  lo>hi {C['k_lo_gt_k_hi']}  "
              f"delta 95% [{C['delta_at_k_lo_interval_95'][0]:+.3f}, {C['delta_at_k_lo_interval_95'][1]:+.3f}]")
        x = D["at_k_lo"]
        print(f"  D twin late: pinned {D['k_pinned']}/{D['steps']}  q {x['q']:.4f}  mu_L {x.get('mu_L', float('nan')):.3f}"
              f"  mu_E {x.get('mu_E', float('nan')):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
