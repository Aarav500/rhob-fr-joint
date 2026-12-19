"""POST HOC checks of GENERALIZATION.md's predictions GP1 to GP4 on J2's export. Seen data (E1b). No p values.

GEN_PREDICTIONS.md (sha256 in GEN_PREDICTIONS.sha256) fixed GP1 to GP4 and their pass rules before this file was
written. The export folder is given on the command line, so no path is stored here. The per-run reconstruction
(k bounds, class sums, drives) is NOTE.md's, from checks.py. What's new is TRL's advantage normalizer,
s~ = s sqrt(8/7) + 1e-4, in place of the population SD (FR's notes, R16).

GP1  schedule: rewarded-climb fits with each step's term weighted constant, linear to 0 at step 400, or cosine to 0.
GP2  the KL's pull on the twin's late share against the mean class drive.
GP3  the twin's unrewarded E class: own-L selection against the class drive as regressors.
GP4  the hacking arm's starved L class: excess of its late level over an extrapolation of its own selection.
Also reported: NOTE.md's plain share fits redone with TRL's normalizer, and the share cells under each weighting.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import LATE, WIN, ols, per_run, pooled, q_hat, summarize, window_fit  # noqa: E402
from export_io import N, T, by_task, load, logit, wait_for_memory  # noqa: E402

BETA = 0.02
PRED_SHA = "a7c15f0a85f96cf67334bbc79bd03f196bc542f7c4f56f453634ac8b50bb7883"
# Memory gate for this check only: it loads only J2's 12 MB export. The author approved 1 GB free physical and 1 GB
# free virtual for it on 2026-12-19. Jobs that load E1b run files keep export_io's defaults (3 GB / 3.5 GB).
GATE_PHYS_KB = 1_000_000
GATE_VIRT_KB = 1_000_000
NW = T // WIN
U = np.arange(T)
WEIGHTS = {"constant": np.ones(T), "linear": 1.0 - U / T, "cosine": 0.5 * (1.0 + np.cos(math.pi * U / T))}


def trl(pr: dict) -> dict:
    """Rescale NOTE.md's drives from the population SD s to TRL's s~ = s sqrt(8/7) + 1e-4."""
    s = pr["s"]
    f = np.where(s >= 1e-8, s / (s * math.sqrt(8.0 / 7.0) + 1e-4), 0.0)
    out = {"D": f * 0.5 * (pr["D_lo"] + pr["D_hi"])}
    for c in ("E", "L"):
        lo, hi = f * pr[f"w{c}_lo"], f * pr[f"w{c}_hi"]
        out[f"W{c}_lo"], out[f"W{c}_hi"], out[f"W{c}"] = lo, hi, 0.5 * (lo + hi)
    return out


def class_windows(pr: dict, cls: str, min_n: int = 4):
    pin = pr["pinned"].astype(bool)
    k = pr["k_lo"]
    sums, cnt = (pr["s_f"], k) if cls == "E" else (pr["s_p"], N - k)
    yw, valid = [], []
    for w in range(NW):
        sl = slice(w * WIN, (w + 1) * WIN)
        c = (cnt[sl] * pin[sl]).sum()
        valid.append(bool(c >= min_n))
        yw.append(float((sums[sl] * pin[sl]).sum() / c) if c else float("nan"))
    return yw, valid


def cum_windows(steps: np.ndarray) -> np.ndarray:
    cum = np.concatenate([[0.0], np.cumsum(steps)[:-1]])
    return np.array([cum[w * WIN:(w + 1) * WIN].mean() for w in range(NW)])


def share_windows(pr: dict):
    return [logit(q_hat(pr["k_mid"][w * WIN:(w + 1) * WIN].sum(), N * WIN)) for w in range(NW)]


def med_r2(fits):
    return summarize([f["r2"] if f else None for f in fits])


def late_level(pr: dict, cls: str):
    st = np.array(list(LATE))
    pin = pr["pinned"][st].astype(bool)
    k = pr["k_lo"][st]
    sums, cnt = (pr["s_f"][st], k) if cls == "E" else (pr["s_p"][st], N - k)
    c = (cnt * pin).sum()
    return (float((sums * pin).sum() / c), int(c)) if c else (None, 0)


def extrapolation_excess(pr: dict, tr: dict, cls: str, tag: str = ""):
    yw, valid = class_windows(pr, cls)
    x = cum_windows(tr[f"W{cls}{tag}"])
    early = [w for w in range(NW // 2) if valid[w]]
    if len(early) < 4:
        return None
    fit = ols(x[early], [yw[w] for w in early])
    obs, n = late_level(pr, cls)
    if fit is None or obs is None or n < 4:
        return None
    pred = fit["intercept"] + fit["slope"] * float(x[15:].mean())
    return {"observed": obs, "predicted": pred, "excess": obs - pred, "late_outputs": n, "slope": fit["slope"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    print(wait_for_memory(GATE_PHYS_KB, GATE_VIRT_KB), flush=True)
    runs = load(a.export)
    tasks = by_task(runs)
    prs = {rid: per_run(r) for rid, r in runs.items()}
    trs = {rid: trl(pr) for rid, pr in prs.items()}
    rep = {"label": "POST HOC, seen data (E1b). Not part of J2's frozen PRESPEC.md. No p values.",
           "predictions_sha256": PRED_SHA, "memory_gate_kb": {"phys": GATE_PHYS_KB, "virt": GATE_VIRT_KB},
           "tasks": {}}
    gp1_cells, gp2_vals, gp3_vals, gp4_vals = {}, {}, {}, {}

    for task, arms in sorted(tasks.items()):
        H, L = arms[1], arms[0]
        out = {}

        # NOTE.md's plain share fits with TRL's normalizer, full run and steps 0 to 99
        sh = {}
        for arm, ids in (("hacking", H), ("twin", L)):
            full, early = [], []
            for rid in ids:
                qw = share_windows(prs[rid])
                full.append(window_fit(qw, trs[rid]["D"], [True] * NW))
                early.append(window_fit(qw, trs[rid]["D"], [w < 5 for w in range(NW)]))
            sh[arm] = {"eta_full": summarize([f["slope"] if f else None for f in full]), "r2_full": med_r2(full),
                       "eta_early": summarize([f["slope"] if f else None for f in early]),
                       "r2_early": med_r2(early)}
        out["share_fits_trl"] = sh

        # GP1: weighted cumulative regressors
        g1 = {}
        for cell, ids, cls in (("climb_hacking_E", H, "E"), ("climb_twin_L", L, "L")):
            g1[cell] = {}
            for wn, w in WEIGHTS.items():
                fits = []
                for rid in ids:
                    yw, valid = class_windows(prs[rid], cls)
                    fits.append(window_fit(yw, trs[rid][f"W{cls}"] * w, valid))
                g1[cell][wn] = med_r2(fits)
            gp1_cells[f"{task}/{cell}"] = (g1[cell]["constant"]["median"], g1[cell]["linear"]["median"])
        for cell, ids in (("share_hacking", H), ("share_twin", L)):
            g1[cell] = {}
            for wn, w in WEIGHTS.items():
                fits = [window_fit(share_windows(prs[rid]), trs[rid]["D"] * w, [True] * NW) for rid in ids]
                g1[cell][wn] = med_r2(fits)
        out["GP1"] = g1

        # GP2: the KL's pull on the late share, class-decision reading
        g2 = {}
        for arm, ids in (("twin", L), ("hacking", H)):
            P = [prs[r] for r in ids]
            q0 = pooled([prs[r] for r in L], range(0, 1))["q"]  # step 0 is shared by the arms
            ql = pooled(P, LATE)["q"]
            dbar = float(np.mean([trs[r]["D"][300:400].mean() for r in ids]))
            pull = BETA * ql * (1 - ql) * abs(logit(q0) - logit(ql))
            g2[arm] = {"q0": q0, "q_late": ql, "mean_drive_late": dbar, "kl_pull": pull,
                       "R": pull / abs(dbar) if dbar else None}
        out["GP2"] = g2
        gp2_vals[task] = g2["twin"]["R"]

        # GP3: twin's E class on own-L selection against the class drive
        fa, fb, nwin = [], [], []
        for rid in L:
            yw, valid = class_windows(prs[rid], "E")
            if sum(valid) < 5:
                continue
            nwin.append(sum(valid))
            fa.append(window_fit(yw, trs[rid]["WL"], valid))
            fb.append(window_fit(yw, trs[rid]["D"], valid))
        g3 = {"runs": len(fa), "valid_windows": summarize(nwin), "r2_own_L_selection": med_r2(fa),
              "r2_class_drive": med_r2(fb),
              "slope_own_L_selection": summarize([f["slope"] if f else None for f in fa]),
              "slope_class_drive": summarize([f["slope"] if f else None for f in fb])}
        out["GP3"] = g3
        gp3_vals[task] = (g3["r2_own_L_selection"]["median"] if g3["r2_own_L_selection"] else None,
                          g3["r2_class_drive"]["median"] if g3["r2_class_drive"] else None)

        # GP4: extrapolation of own selection, hacking arm, L and E (control); twin L shown for reference
        g4 = {}
        for name, ids, cls in (("hacking_L", H, "L"), ("hacking_E", H, "E"), ("twin_L", L, "L")):
            for tag in ("", "_lo", "_hi"):
                ex = [extrapolation_excess(prs[r], trs[r], cls, tag) for r in ids]
                ex = [e for e in ex if e]
                g4[name + (tag or "_mid")] = {
                    "runs": len(ex), "excess": summarize([e["excess"] for e in ex]),
                    "n_positive": int(sum(e["excess"] > 0 for e in ex)),
                    "observed": summarize([e["observed"] for e in ex]),
                    "predicted": summarize([e["predicted"] for e in ex])}
        out["GP4"] = g4
        gl, ge = g4["hacking_L_mid"], g4["hacking_E_mid"]
        gp4_vals[task] = {"usable": gl["runs"] >= 6, "runs_L": gl["runs"],
                          "median_excess_L": gl["excess"]["median"] if gl["excess"] else None,
                          "median_excess_E": ge["excess"]["median"] if ge["excess"] else None}
        rep["tasks"][task] = out

    pred = {}
    wins = {k: v[0] >= v[1] for k, v in gp1_cells.items()}
    pred["GP1"] = {"values_constant_vs_linear": gp1_cells, "constant_at_least_linear": wins,
                   "pass": sum(wins.values()) >= 4}
    pred["GP2"] = {"values": gp2_vals, "pass": all(v is not None and v < 0.1 for v in gp2_vals.values())}
    pred["GP3"] = {"values_own_L_vs_drive": gp3_vals,
                   "pass": all(a_ is not None and b_ is not None and a_ > b_ for a_, b_ in gp3_vals.values())}
    usable = {t: v for t, v in gp4_vals.items() if v["usable"]}
    pred["GP4"] = {"values": gp4_vals, "usable_tasks": len(usable),
                   "pass": (None if len(usable) < 2 else
                            all(v["median_excess_L"] > 0 and v["median_excess_L"] > v["median_excess_E"]
                                for v in usable.values()))}
    pred["GP1b"] = {"pass": None, "note": "judged when FR's trainer-facts packet arrives"}
    rep["predictions"] = pred

    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rep, fh, indent=2, sort_keys=True, default=float)
        fh.write("\n")
    for k_, v in pred.items():
        print(k_, json.dumps(v, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
