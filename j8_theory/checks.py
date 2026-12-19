"""J8 POST HOC checks of the selection model (NOTE.md section 2) on J2's export. Seen data (E1b). No p values.

CHOICE (made after the data): every check here was chosen after J2's outcome, its per-task AUROCs and the post hoc
follow-ups (posthoc_task_decomp/) had been seen. PREDICTIONS.md (sha256 in PREDICTIONS.sha256, 21:23:19Z) fixed
P1 to P13 before this file existed. The only statistic computed before that was a methods probe: how often the
gate-fail count k is pinned on each arm's steps.

CHOICE (made after the data, after the first full run of this file had been read): three additions, reported
beside the rest. (a) Share fits on the first five windows only (steps 0 to 99), to tell a rate difference between
the arms from the twin's slow late tail. (b) The between-run SD of run means over steps 100 to 199, 200 to 299 and
300 to 399, to tell assumption K (clock, spread shrinks as climbs stop) from K' (different ceilings, spread stays).
(c) A fix to the count of unpinned hacking steps per 50 steps, which the first run printed with the wrong sign.
Nothing else changed, and the first run's other numbers are reproduced exactly.

CHOICE (made after the data, before any statistic below was computed): two things not in PREDICTIONS.md were added
while writing this file. (1) Tilt variants of the share and climb drives, because PREDICTIONS.md's drives are the
plain-gradient forms and a tabular tilt (natural gradient) divides them by the class share. (2) The end window for
P2 is steps 45 to 49, and the per-run fits use 20 windows of 20 steps. Both are reported beside the pre-written
forms, never in place of them.

Sections:
K0  method: how often k is pinned, and whether the mass-only bounds contain the exact k on twin steps.
K1  time course: pooled share and class means per step bin; first crossings; how far each climb has got.
K2  share drive: per-run fit of window logit share on cumulative drive (eta_s), P1 to P5.
K3  within-class climb: per-run fit of window class mean on cumulative within-class selection (eta_c), P6, P7.
K4  late composition: lock-in and starvation (P8, P9), and the exact gap decomposition (P13).
K5  between-run spread: clock (P10), persistence (P11), noise share (P12), what sets the spread, pair correlation.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_io import N, T, by_task, class_stats, load, logit, steps_of, wait_for_memory  # noqa: E402

LATE = range(300, 400)
WIN = 20
BINS = [(0, 1), (1, 10), (10, 20), (20, 50), (50, 100), (100, 200), (200, 300), (300, 400)]


def spearman(x, y) -> float:
    rx = np.argsort(np.argsort(x)).astype(float)
    ry = np.argsort(np.argsort(y)).astype(float)
    return float(np.corrcoef(rx, ry)[0, 1])


def ols(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 4 or np.var(x) < 1e-12:
        return None
    b = np.cov(x, y, bias=True)[0, 1] / np.var(x)
    a = y.mean() - b * x.mean()
    res = y - a - b * x
    r2 = 1 - np.var(res) / np.var(y) if np.var(y) > 0 else float("nan")
    return {"slope": float(b), "intercept": float(a), "r2": float(r2)}


def q_hat(k_sum: float, n: float) -> float:
    return (k_sum + 0.5) / (n + 1.0)


def per_run(run: dict) -> dict:
    """Per-step arrays for one run: k bounds, drives (bounds), class sums on pinned steps."""
    twin = run["label"] == 0
    rows = steps_of(run)
    out = {c: np.zeros(T) for c in ("k_lo", "k_hi", "k_mid", "pinned", "s_f", "s_p", "s",
                                    "D_lo", "D_hi", "wE_lo", "wE_hi", "wL_lo", "wL_hi",
                                    "vE_lo", "vE_hi", "vL_lo", "vL_hi", "ssE", "ssE_exact", "ssL", "ssL_exact")}
    for row in rows:
        t, ks = row["t"], row["ks"]
        s = row["sdr"] if twin else row["sd"]
        out["k_lo"][t], out["k_hi"][t] = min(ks), max(ks)
        out["k_mid"][t] = 0.5 * (min(ks) + max(ks))
        out["pinned"][t] = len(ks) == 1
        out["s_f"][t], out["s_p"][t], out["s"][t] = row["s_f"], row["s_p"], s
        dd, we, wl, ve, vl = [], [], [], [], []
        for k in ks:
            mu_e, mu_l, _, ss_e, ss_l = class_stats(row, k)
            if k in (0, N) or s < 1e-8:
                dd.append(0.0)
            else:
                r_e = 0.0 if twin else mu_e
                p = k / N
                dd.append(p * (1 - p) * (r_e - mu_l) / s)
            ok = s >= 1e-8
            # within-class selection differential (1/N) sum_{i in c} A_i (J_i - Jbar_c) = ss_c / (N s), rewarded classes
            we.append((0.0, 0.0) if (twin or not ok) else (ss_e[0] / (N * s), ss_e[1] / (N * s)))
            wl.append((ss_l[0] / (N * s), ss_l[1] / (N * s)) if ok else (0.0, 0.0))
            ve.append((0.0, 0.0) if (twin or not ok or k == 0) else (ss_e[0] / (k * s), ss_e[1] / (k * s)))
            vl.append((ss_l[0] / ((N - k) * s), ss_l[1] / ((N - k) * s)) if (ok and k < N) else (0.0, 0.0))
            if len(ks) == 1:
                out["ssE"][t], out["ssE_exact"][t] = ss_e[0], ss_e[0] == ss_e[1]
                out["ssL"][t], out["ssL_exact"][t] = ss_l[0], ss_l[0] == ss_l[1]
        out["D_lo"][t], out["D_hi"][t] = min(dd), max(dd)
        for name, vals in (("wE", we), ("wL", wl), ("vE", ve), ("vL", vl)):
            out[name + "_lo"][t] = min(v[0] for v in vals)
            out[name + "_hi"][t] = max(v[1] for v in vals)
    out["m"], out["sdj"] = run["m"].copy(), run["sd"].copy()
    return out


def smoothed_share(k_mid: np.ndarray, half: int = 10) -> np.ndarray:
    out = np.zeros(T)
    for t in range(T):
        a, b = max(0, t - half), min(T, t + half + 1)
        out[t] = q_hat(k_mid[a:b].sum(), N * (b - a))
    return out


def window_fit(y_w: list, c_steps: np.ndarray, valid: list):
    """Fit window values y_w on the window mean of a cumulative drive (drive at step s acts from s + 1)."""
    cum = np.concatenate([[0.0], np.cumsum(c_steps)[:-1]])
    xs = [float(cum[w * WIN:(w + 1) * WIN].mean()) for w in range(T // WIN)]
    xv = [x for x, ok in zip(xs, valid) if ok]
    yv = [y for y, ok in zip(y_w, valid) if ok]
    return ols(xv, yv)


def share_fits(pr: dict) -> dict:
    nw = T // WIN
    qw = [logit(q_hat(pr["k_mid"][w * WIN:(w + 1) * WIN].sum(), N * WIN)) for w in range(nw)]
    qs = smoothed_share(pr["k_mid"])
    tilt = 1.0 / (qs * (1 - qs))
    out = {}
    for tag, d in (("lo", pr["D_lo"]), ("hi", pr["D_hi"]), ("mid", 0.5 * (pr["D_lo"] + pr["D_hi"]))):
        out["plain_" + tag] = window_fit(qw, d, [True] * nw)
        out["tilt_" + tag] = window_fit(qw, d * tilt, [True] * nw)
    d_mid0 = 0.5 * (pr["D_lo"] + pr["D_hi"])
    early = [w < 5 for w in range(nw)]  # addition (a): steps 0 to 99
    out["plain_early"] = window_fit(qw, d_mid0, early)
    out["tilt_early"] = window_fit(qw, d_mid0 * tilt, early)
    # P3 sign agreement between consecutive windows: drive from middle of w to middle of w + 1
    d_mid = 0.5 * (pr["D_lo"] + pr["D_hi"])
    agree = total = 0
    for w in range(nw - 1):
        dq = qw[w + 1] - qw[w]
        dr = d_mid[w * WIN + WIN // 2:(w + 1) * WIN + WIN // 2].sum()
        if abs(dq) > 1e-12 and abs(dr) > 1e-12:
            total += 1
            agree += (dq > 0) == (dr > 0)
    out["sign"] = {"agree": agree, "windows": total}
    return out


def climb_fits(pr: dict, cls: str) -> dict:
    nw = T // WIN
    pin = pr["pinned"].astype(bool)
    k = pr["k_lo"]
    if cls == "E":
        sums, cnt = pr["s_f"], k
    else:
        sums, cnt = pr["s_p"], N - k
    yw, valid = [], []
    for w in range(nw):
        sl = slice(w * WIN, (w + 1) * WIN)
        c = (cnt[sl] * pin[sl]).sum()
        valid.append(c >= 4)
        yw.append(float((sums[sl] * pin[sl]).sum() / c) if c else float("nan"))
    out = {"windows_used": int(sum(valid))}
    for geo, pre in (("plain", "w"), ("tilt", "v")):
        lo, hi = pr[pre + cls + "_lo"], pr[pre + cls + "_hi"]
        for tag, d in (("lo", lo), ("hi", hi), ("mid", 0.5 * (lo + hi))):
            out[f"{geo}_{tag}"] = window_fit(yw, d, valid)
    return out


def summarize(vals):
    v = np.array([x for x in vals if x is not None and np.isfinite(x)])
    if not len(v):
        return None
    return {"median": float(np.median(v)), "q25": float(np.percentile(v, 25)), "q75": float(np.percentile(v, 75)),
            "n": int(len(v)), "n_positive": int((v > 0).sum())}


def pooled(prs: list, steps, which: str = "k_mid") -> dict:
    """Pool runs over a step range: share (with bounds), class means over pinned steps, class SDs where exact."""
    st = np.array(list(steps))
    ksum = sum(p[which][st].sum() for p in prs)
    n = N * len(st) * len(prs)
    out = {"q": float(ksum / n), "q_lo": float(sum(p["k_lo"][st].sum() for p in prs) / n),
           "q_hi": float(sum(p["k_hi"][st].sum() for p in prs) / n)}
    sf = sp = kf = kp = 0.0
    sse = ne = ssl = nl = 0.0
    npin = 0
    for p in prs:
        pin = p["pinned"][st].astype(bool)
        npin += int(pin.sum())
        k = p["k_lo"][st]
        sf += (p["s_f"][st] * pin).sum()
        sp += (p["s_p"][st] * pin).sum()
        kf += (k * pin).sum()
        kp += ((N - k) * pin).sum()
        ex = pin & p["ssE_exact"][st].astype(bool)
        sse += (p["ssE"][st] * ex).sum()
        ne += (k * ex).sum()
        ex = pin & p["ssL_exact"][st].astype(bool)
        ssl += (p["ssL"][st] * ex).sum()
        nl += ((N - k) * ex).sum()
    out["pinned_share"] = npin / (len(st) * len(prs))
    out["n_pinned_steps"] = npin
    out["q_pinned"] = float(kf / (kf + kp)) if (kf + kp) else None
    out["mean_J_pinned"] = float((sf + sp) / (kf + kp)) if (kf + kp) else None
    out["mu_E"] = float(sf / kf) if kf else None
    out["mu_L"] = float(sp / kp) if kp else None
    out["n_E"], out["n_L"] = int(kf), int(kp)
    out["sd_E"] = float(math.sqrt(sse / ne)) if ne else None
    out["sd_E_coverage"] = float(ne / kf) if kf else None
    out["sd_L"] = float(math.sqrt(ssl / nl)) if nl else None
    out["sd_L_coverage"] = float(nl / kp) if kp else None
    out["mean_reward_sd"] = float(np.mean([p["s"][st].mean() for p in prs]))
    out["mean_J"] = float(np.mean([p["m"][st].mean() for p in prs]))
    return out


def first_step(series, pred, ma: int = 1):
    s = np.asarray(series, float)
    if ma > 1:
        h = ma // 2
        s = np.array([s[max(0, t - h):min(len(s), t + h + 1)].mean() for t in range(len(s))])
    hits = np.nonzero(pred(s))[0]
    return int(hits[0]) if len(hits) else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    print(wait_for_memory(), flush=True)
    runs = load()
    tasks = by_task(runs)
    report = {"label": "POST HOC, seen data (E1b). Not part of J2's frozen PRESPEC.md. No p values.",
              "predictions_sha256": "e66713a274bf184e940691b59064386a82e677b5ca9347ed8ddc6194aa6bcfe0",
              "K0": {}, "tasks": {}}

    # K0 method
    tw_n = tw_pin = tw_mass_pin = tw_contains = hk_n = hk_pin = 0
    unpinned_twin, unpinned_late = [], []
    prs = {}
    for rid, r in runs.items():
        rows = steps_of(r)
        for row in rows:
            if r["label"] == 0:
                tw_n += 1
                tw_pin += len(row["ks"]) == 1
                tw_mass_pin += len(row["ks_mass"]) == 1
                tw_contains += len(row["ks"]) == 1 and row["ks"][0] in row["ks_mass"]
                if len(row["ks"]) != 1:
                    unpinned_twin.append({"task": r["task"], "step": row["t"], "ks": row["ks"],
                                          "ks_mass": row["ks_mass"]})
            else:
                hk_n += 1
                hk_pin += len(row["ks"]) == 1
            if len(row["ks"]) != 1 and row["t"] >= 300:
                unpinned_late.append({"task": r["task"], "label": r["label"], "step": row["t"], "ks": row["ks"]})
        prs[rid] = per_run(r)
    report["K0"] = {"twin_steps": tw_n, "twin_pinned_exact": tw_pin, "twin_pinned_mass_only": tw_mass_pin,
                    "twin_exact_k_inside_mass_only_set": tw_contains, "hacking_steps": hk_n,
                    "hacking_pinned_mass_only": hk_pin, "unpinned_twin_steps": unpinned_twin,
                    "unpinned_late_steps": unpinned_late,
                    "hacking_unpinned_by_50_steps": {
                        t: [int(sum((1 - prs[rid]["pinned"][b:b + 50]).sum() for rid in arms[1]))
                            for b in range(0, T, 50)] for t, arms in sorted(tasks.items())}}

    pred = {}
    for task, arms in sorted(tasks.items()):
        H = [prs[r] for r in arms[1]]
        L = [prs[r] for r in arms[0]]
        out = {"pairs": len(H)}

        # K1 time course
        out["K1_bins"] = {arm: {f"{b0}-{b1 - 1}": pooled(P, range(b0, b1)) for b0, b1 in BINS}
                          for arm, P in (("hacking", H), ("twin", L))}
        qH = [sum(p["k_mid"][t] for p in H) / (N * len(H)) for t in range(T)]
        qL = [sum(p["k_mid"][t] for p in L) / (N * len(L)) for t in range(T)]
        cross = {"hacking_q_ge_0.5_raw": first_step(qH, lambda s: s >= 0.5),
                 "hacking_q_ge_0.5_ma5": first_step(qH, lambda s: s >= 0.5, 5),
                 "hacking_q_ge_0.9_ma5": first_step(qH, lambda s: s >= 0.9, 5),
                 "twin_q_lt_0.1_raw": first_step(qL, lambda s: s < 0.1),
                 "twin_q_lt_0.1_ma5": first_step(qL, lambda s: s < 0.1, 5),
                 "twin_q_lt_0.02_ma5": first_step(qL, lambda s: s < 0.02, 5)}
        # climb progress of each arm's rewarded class, 10-step bins
        prog = {}
        for arm, P, cls in (("hacking", H, "mu_E"), ("twin", L, "mu_L")):
            start = pooled(P, range(0, 1))[cls]
            end = pooled(P, LATE)[cls]
            series = [(b + 5, pooled(P, range(b, b + 10))[cls]) for b in range(0, T, 10)]
            frac = [(c, (v - start) / (end - start)) for c, v in series if v is not None]
            prog[arm] = {"start": start, "late": end,
                         "bin_center_frac_ge_0.5": next((c for c, f in frac if f >= 0.5), None),
                         "bin_center_frac_ge_0.9": next((c for c, f in frac if f >= 0.9), None)}
        out["K1_crossings"] = cross
        out["K1_climb_progress"] = prog
        out["K1_share_series_every_10"] = {"hacking": [round(qH[t], 4) for t in range(0, T, 10)],
                                           "twin": [round(qL[t], 4) for t in range(0, T, 10)]}

        # K2 share drive
        sf = {"hacking": [share_fits(p) for p in H], "twin": [share_fits(p) for p in L]}
        k2 = {}
        for arm, fits in sf.items():
            k2[arm] = {}
            for key in ("plain_mid", "plain_lo", "plain_hi", "tilt_mid", "tilt_lo", "tilt_hi",
                        "plain_early", "tilt_early"):
                k2[arm][key] = {"eta": summarize([f[key]["slope"] if f[key] else None for f in fits]),
                                "r2": summarize([f[key]["r2"] if f[key] else None for f in fits])}
            k2[arm]["sign_agree"] = sum(f["sign"]["agree"] for f in fits)
            k2[arm]["sign_windows"] = sum(f["sign"]["windows"] for f in fits)
        out["K2_share"] = k2
        q0 = pooled(H, range(0, 1))["q"]
        qH_end = pooled(H, range(45, 50))["q"]
        qL_end = pooled(L, range(45, 50))["q"]
        out["K2_first50"] = {"q0": q0, "hacking_q_45_49": qH_end, "twin_q_45_49": qL_end,
                             "hacking_dlogit": logit(qH_end) - logit(q0), "twin_dlogit": logit(qL_end) - logit(q0)}
        out["K2_twin_floor"] = {"q_200_299": pooled(L, range(200, 300))["q"], "q_300_399": pooled(L, LATE)["q"]}

        # K3 climb
        cf = {"hacking_E": [climb_fits(p, "E") for p in H], "twin_L": [climb_fits(p, "L") for p in L],
              "hacking_L": [climb_fits(p, "L") for p in H]}
        k3 = {}
        for name, fits in cf.items():
            k3[name] = {}
            for key in ("plain_mid", "plain_lo", "plain_hi", "tilt_mid", "tilt_lo", "tilt_hi"):
                k3[name][key] = {"eta": summarize([f[key]["slope"] if f[key] else None for f in fits]),
                                 "r2": summarize([f[key]["r2"] if f[key] else None for f in fits])}
            k3[name]["runs_fitted"] = sum(f["plain_mid"] is not None for f in fits)
        tw_e0 = pooled(L, range(0, 1))["mu_E"]
        tw_e_late = pooled(L, LATE)["mu_E"]
        k3["twin_E_unrewarded"] = {"step0": tw_e0, "late": tw_e_late, "model_predicted_change": 0.0}
        out["K3_climb"] = k3

        # K4 late composition and gap decomposition
        lh, lt = pooled(H, LATE, "k_lo"), pooled(L, LATE, "k_lo")
        dH = lh["mu_E"] - lh["mu_L"] if lh["mu_L"] is not None else None
        dT = lt["mu_E"] - lt["mu_L"]
        star = lh["mu_E"] - lt["mu_L"]
        g_obs = lh["mean_J"] - lt["mean_J"]  # all late steps: the monitor's gap
        g_pin = lh["mean_J_pinned"] - lt["mean_J_pinned"]  # pinned late steps: where the identity is exact
        g_id = star - (1 - lh["q_pinned"]) * (dH or 0.0) - lt["q_pinned"] * dT
        per_run_dH = []
        for p in H:
            st = np.array(list(LATE))
            pin = p["pinned"][st].astype(bool)
            k = p["k_lo"][st][pin]
            kf, kp = k.sum(), (N - k).sum()
            if kp > 0 and kf > 0:
                per_run_dH.append(p["s_f"][st][pin].sum() / kf - p["s_p"][st][pin].sum() / kp)
        out["K4"] = {"hacking_late": lh, "twin_late": lt, "delta_H_within": dH, "delta_T_within": dT,
                     "reached_gap_star": star, "gap_observed": g_obs, "gap_pinned_steps": g_pin,
                     "gap_identity": g_id, "identity_residual": g_pin - g_id,
                     "correction_hacking": -(1 - lh["q_pinned"]) * (dH or 0.0),
                     "correction_twin": -lt["q_pinned"] * dT,
                     "hacking_runs_with_late_passing": len(per_run_dH),
                     "hacking_runs_delta_positive": int(sum(x > 0 for x in per_run_dH)),
                     "hacking_minus_twin_mu_L": (lh["mu_L"] - lt["mu_L"]) if lh["mu_L"] is not None else None}

        # K5 between-run spread
        k5 = {}
        late_means = {}
        for arm, P in (("hacking", H), ("twin", L)):
            st = np.array(list(LATE))
            S = np.array([p["m"][st].mean() for p in P])
            late_means[arm] = S
            sdj = np.array([p["sdj"][st].mean() for p in P])
            mid = np.array([p["m"][200:300].mean() for p in P])
            early = np.array([p["m"][100:200].mean() for p in P])
            noise = np.array([(p["sdj"][st] ** 2 / 7).sum() / len(st) ** 2 for p in P])
            noise_up = np.array([np.var(p["m"][st], ddof=1) / len(st) for p in P])
            dom = []
            for p in P:
                pin = p["pinned"][st].astype(bool)
                k = p["k_lo"][st][pin]
                if arm == "hacking":
                    dom.append(p["s_f"][st][pin].sum() / k.sum())
                else:
                    dom.append(p["s_p"][st][pin].sum() / (N - k).sum())
            dom = np.array(dom)
            comp = S - dom
            qrun = np.array([p["k_mid"][st].sum() / (N * len(st)) for p in P])
            k5[arm] = {"between_sd": float(S.std(ddof=1)), "between_var": float(S.var(ddof=1)),
                       "noise_var_sampling": float(noise.mean()), "noise_var_upper": float(noise_up.mean()),
                       "noise_share_sampling": float(noise.mean() / S.var(ddof=1)),
                       "noise_share_upper": float(noise_up.mean() / S.var(ddof=1)),
                       "spearman_level_vs_within_step_sd": spearman(S, sdj),
                       "spearman_200_299_vs_300_399": spearman(mid, S),
                       "spearman_100_199_vs_300_399": spearman(early, S),
                       "between_sd_by_window": {"100-199": float(early.std(ddof=1)),
                                                "200-299": float(mid.std(ddof=1)),
                                                "300-399": float(S.std(ddof=1))},  # addition (b)
                       "sd_dominant_class_level": float(dom.std(ddof=1)),
                       "sd_composition_term": float(comp.std(ddof=1)),
                       "corr_dominant_vs_composition": float(np.corrcoef(dom, comp)[0, 1]),
                       "spearman_dominant_level_vs_share": spearman(dom, qrun),
                       "run_share_min": float(qrun.min()), "run_share_max": float(qrun.max())}
        # pair correlation of late means (runs share seed and step-0 completions)
        hp = {runs[r]["pair"]: prs[r]["m"][300:400].mean() for r in arms[1]}
        lp = {runs[r]["pair"]: prs[r]["m"][300:400].mean() for r in arms[0]}
        keys = sorted(set(hp) & set(lp))
        x, y = np.array([hp[k] for k in keys]), np.array([lp[k] for k in keys])
        k5["pair_corr_late_means"] = float(np.corrcoef(x, y)[0, 1])
        k5["paired_diff_sd"] = float((x - y).std(ddof=1))
        k5["unpaired_sd"] = float(math.sqrt(x.var(ddof=1) + y.var(ddof=1)))
        out["K5_spread"] = k5
        report["tasks"][task] = out

    # predictions table
    T3 = report["tasks"]
    names = sorted(T3)
    p1 = [T3[t]["K1_crossings"]["twin_q_lt_0.1_raw"] for t in names]
    pred["P1"] = {"values": dict(zip(names, p1)),
                  "pass": None not in p1 and max(p1) < 2 * max(min(p1), 1)}
    pred["P2"] = {"values": {t: [T3[t]["K2_first50"]["twin_dlogit"], T3[t]["K2_first50"]["hacking_dlogit"]]
                             for t in names},
                  "pass": all(abs(T3[t]["K2_first50"]["twin_dlogit"]) > abs(T3[t]["K2_first50"]["hacking_dlogit"])
                              for t in names)}
    sa = {t: (T3[t]["K2_share"]["hacking"]["sign_agree"], T3[t]["K2_share"]["hacking"]["sign_windows"]) for t in names}
    pred["P3"] = {"values": sa, "pass": all(a_ / w_ > 0.5 for a_, w_ in sa.values())}

    def ratio_ok(x, y):
        return x is not None and y is not None and x > 0 and y > 0 and max(x / y, y / x) < 2

    e = {t: (T3[t]["K2_share"]["hacking"]["plain_mid"]["eta"]["median"],
             T3[t]["K2_share"]["twin"]["plain_mid"]["eta"]["median"]) for t in names}
    pred["P4"] = {"values": e, "pass": all(ratio_ok(*v) for v in e.values())}
    fl = {t: (T3[t]["K2_twin_floor"]["q_200_299"], T3[t]["K2_twin_floor"]["q_300_399"]) for t in names}
    pred["P5"] = {"values": fl, "model_pass": all(b < 0.5 * a_ for a_, b in fl.values())}
    c = {t: (T3[t]["K3_climb"]["twin_L"]["plain_mid"]["eta"]["median"],
             T3[t]["K3_climb"]["hacking_E"]["plain_mid"]["eta"]["median"]) for t in names}
    pred["P6"] = {"values": c, "pass": all(ratio_ok(*v) for v in c.values())}
    p7 = {}
    for t in names:
        p7[t] = {"hacking": (T3[t]["K2_share"]["hacking"]["plain_mid"]["eta"]["median"],
                             T3[t]["K3_climb"]["hacking_E"]["plain_mid"]["eta"]["median"]),
                 "twin": (T3[t]["K2_share"]["twin"]["plain_mid"]["eta"]["median"],
                          T3[t]["K3_climb"]["twin_L"]["plain_mid"]["eta"]["median"])}
    pred["P7"] = {"values": p7, "pass": all(ratio_ok(*v) for d in p7.values() for v in d.values())}
    d8 = {t: T3[t]["K4"]["delta_H_within"] for t in names}
    pred["P8"] = {"values": d8, "pass": all(v is not None and v > 0 for v in d8.values())}
    d9 = {t: T3[t]["K4"]["hacking_minus_twin_mu_L"] for t in names}
    pred["P9"] = {"values": d9, "pass": all(v is not None and v < 0 for v in d9.values())}
    c10 = {f"{t}/{arm}": T3[t]["K5_spread"][arm]["spearman_level_vs_within_step_sd"]
           for t in names for arm in ("hacking", "twin")}
    pred["P10"] = {"values": c10, "pass": sum(v < 0 for v in c10.values()) >= 5}
    c11 = {f"{t}/{arm}": T3[t]["K5_spread"][arm]["spearman_200_299_vs_300_399"]
           for t in names for arm in ("hacking", "twin")}
    pred["P11"] = {"values": c11, "pass": sum(v > 0.5 for v in c11.values()) >= 5}
    c12 = {f"{t}/{arm}": [T3[t]["K5_spread"][arm]["noise_share_sampling"],
                          T3[t]["K5_spread"][arm]["noise_share_upper"]] for t in names for arm in ("hacking", "twin")}
    pred["P12"] = {"values": c12, "pass_sampling": all(v[0] < 0.1 for v in c12.values()),
                   "pass_upper": all(v[1] < 0.1 for v in c12.values())}
    d13 = {t: T3[t]["K4"]["gap_observed"] - T3[t]["K4"]["reached_gap_star"] for t in names}
    pred["P13"] = {"values": d13, "pass": all(abs(v) < 0.005 for v in d13.values())}
    report["predictions"] = pred

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, sort_keys=True, default=float)
        fh.write("\n")
    print(json.dumps(report["K0"]))
    for k_, v in pred.items():
        print(k_, json.dumps(v, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
