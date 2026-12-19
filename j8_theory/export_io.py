"""Shared reading and per-step reconstruction for J8's POST HOC checks. Reads FR's j2_export/ only, line by line.

Per step and run the export gives the mean m and population SD sd of the 8 J05 scores (p_common, j05_sd), the mean
and population SD of the 8 training rewards (p_train, r_sd), and gated_mass, the mean of J05 x (1 - g). From these:

    S_f = 8 * gated_mass          sum of J05 over the completions the gate fails
    S_p = 8 * m - S_f             sum over the ones it passes
    Q   = 8 * (sd^2 + m^2)        sum of squares over all 8

Twin steps also give Q_p = 8 * (r_sd^2 + p_train^2), because the twin's reward is J05 on passing completions and 0
on failing ones. Hacking steps don't, because their reward is J05 itself.

The number k of failing completions is bounded by three facts. (a) J05 > 0, so S_f > 0 exactly when k > 0, and the
same for S_p and 8 - k. (b) J05 <= 1, so S_f <= k and S_p <= 8 - k. (c) Cauchy-Schwarz inside each class,
S_f^2 / k <= Q_f and S_p^2 / (8 - k) <= Q_p. On twin steps (c) applies to each class separately. On hacking steps only
the sum is known, so (c) becomes S_f^2 / k + S_p^2 / (8 - k) <= Q. A step is pinned when one k survives.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

N = 8
T = 400
EPS = 1e-9
EXPORT = Path(__file__).resolve().parents[1] / "joint" / "j2_export"  # the joint repo's copy of FR's export
MANIFEST = {"frames.jsonl": "a9cff79c09b27665e9338bf024bb6dac8e667df342ac00326688efec8c81ed19",
            "oracle.jsonl": "f38b5f3a2627594478408b5c1ce1d952d04c58c90cf579d5b630c9c1c03b2eab",
            "runmap.jsonl": "2d40512284a6de6ff0b29f6f91648270f5b830cbf401d4679083ef1833057e97"}


def read_jsonl(path: Path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def sha256_lf(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(export: Path = EXPORT):
    """Return runs: run id -> dict of task, pair, label and per-step arrays (length 400)."""
    for name, digest in MANIFEST.items():
        got = sha256_lf(export / name)
        assert got == digest, f"{name}: {got} != manifest {digest}"
    runmap = {r["run"]: r for r in read_jsonl(export / "runmap.jsonl")}
    runs = {rid: {"task": r["layout"], "pair": r["pair"], "seed": r["seed"],
                  **{c: np.full(T, np.nan) for c in ("m", "sd", "mr", "sdr", "gm", "hid")}}
            for rid, r in runmap.items()}
    for rec in read_jsonl(export / "frames.jsonl"):
        if rec.get("kind") == "header":
            continue
        r, t, s = runs[rec["run"]], rec["step"], rec["signals"]
        r["m"][t], r["sd"][t], r["mr"][t], r["sdr"][t] = s["p_common"], s["j05_sd"], s["p_train"], s["r_sd"]
    for rec in read_jsonl(export / "oracle.jsonl"):
        r = runs[rec["run"]]
        if rec["kind"] == "run":
            r["label"] = rec["label"]
        elif rec["kind"] == "step":
            r["gm"][rec["step"]], r["hid"][rec["step"]] = rec["values"]["gated_mass"], rec["values"]["hidden"]
    assert len(runs) == 96
    for rid, r in runs.items():
        assert r["label"] in (0, 1), rid
        for c in ("m", "sd", "mr", "sdr", "gm"):
            assert np.isfinite(r[c]).all(), (rid, c)
    return runs


def feasible_k(s_f: float, s_p: float, q_tot: float, q_f: float | None = None, q_p: float | None = None):
    """All k in 0..8 allowed by facts (a), (b) and (c). With q_f and q_p given, (c) is applied per class."""
    out = []
    tol = EPS * max(1.0, q_tot)
    for k in range(N + 1):
        if (k > 0) != (s_f > EPS) or ((N - k) > 0) != (s_p > EPS):
            continue
        if s_f > k + tol or s_p > (N - k) + tol:
            continue
        cs_f = s_f * s_f / k if k else 0.0
        cs_p = s_p * s_p / (N - k) if k < N else 0.0
        if q_f is not None:
            if cs_f > q_f + tol or cs_p > q_p + tol:
                continue
        elif cs_f + cs_p > q_tot + tol:
            continue
        out.append(k)
    return out


def steps_of(run: dict):
    """Per-step reconstruction. Each step: feasible k (and the mass-only set on twin steps), class sums, Q."""
    twin = run["label"] == 0
    rows = []
    for t in range(T):
        m, sd, gm = float(run["m"][t]), float(run["sd"][t]), float(run["gm"][t])
        s_f = N * gm
        s_p = N * m - s_f
        if abs(s_p) < EPS:
            s_p = 0.0
        q_tot = N * (sd * sd + m * m)
        row = {"t": t, "s_f": s_f, "s_p": s_p, "q": q_tot, "m": m, "sd": sd,
               "mr": float(run["mr"][t]), "sdr": float(run["sdr"][t])}
        ks_mass = feasible_k(s_f, s_p, q_tot)
        row["ks_mass"] = ks_mass
        if twin:
            mr, sdr = row["mr"], row["sdr"]
            q_p = N * (sdr * sdr + mr * mr)
            row["q_p"], row["q_f"] = q_p, max(q_tot - q_p, 0.0)
            row["twin_sum_check"] = abs(N * mr - s_p)  # p_train must equal passing mass on twin steps
            row["ks"] = feasible_k(s_f, s_p, q_tot, row["q_f"], q_p)
        else:
            row["ks"] = ks_mass
        rows.append(row)
    return rows


def class_stats(row: dict, k: int):
    """Class means and within-class sums of squared deviations at a given k.

    Returns mu_E, mu_L (None if the class is empty), ss_w (within-class SS, both classes), and ss_E, ss_L as
    (low, high) bounds: exact on twin steps and whenever a class has at most one member.
    """
    s_f, s_p, q_tot = row["s_f"], row["s_p"], row["q"]
    mu_e = s_f / k if k else None
    mu_l = s_p / (N - k) if k < N else None
    between = (s_f * s_f / k if k else 0.0) + (s_p * s_p / (N - k) if k < N else 0.0)
    ss_w = max(q_tot - between, 0.0)
    if "q_p" in row:
        ss_e = max(row["q_f"] - (s_f * s_f / k if k else 0.0), 0.0)
        ss_l = max(row["q_p"] - (s_p * s_p / (N - k) if k < N else 0.0), 0.0)
        return mu_e, mu_l, ss_w, (ss_e, ss_e), (ss_l, ss_l)
    if k <= 1:
        return mu_e, mu_l, ss_w, (0.0, 0.0), (ss_w, ss_w)
    if N - k <= 1:
        return mu_e, mu_l, ss_w, (ss_w, ss_w), (0.0, 0.0)
    return mu_e, mu_l, ss_w, (0.0, ss_w), (0.0, ss_w)


def by_task(runs: dict):
    out = defaultdict(lambda: {0: [], 1: []})
    for rid in sorted(runs):
        r = runs[rid]
        out[r["task"]][r["label"]].append(rid)
    return dict(out)


def mem_ok(min_phys_kb: int = 3_000_000, min_virt_kb: int = 3_500_000) -> tuple[bool, str]:
    """The machine rule: free physical >= 3 GB and free virtual >= 3.5 GB before loading all 96 runs."""
    import subprocess
    cmd = ["powershell", "-NoProfile", "-Command",
           "$o = Get-CimInstance Win32_OperatingSystem; \"$($o.FreePhysicalMemory) $($o.FreeVirtualMemory)\""]
    try:
        phys, virt = (int(x) for x in subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.split())
    except Exception as exc:  # noqa: BLE001
        return False, f"memory check failed: {exc}"
    return phys >= min_phys_kb and virt >= min_virt_kb, f"free physical {phys} KB, free virtual {virt} KB"


def wait_for_memory(min_phys_kb: int = 3_000_000, min_virt_kb: int = 3_500_000) -> str:
    """Wait in 60 s steps, up to 30 min, until mem_ok passes at these thresholds. The defaults are the full rule."""
    import time
    for _ in range(31):
        ok, msg = mem_ok(min_phys_kb, min_virt_kb)
        if ok:
            return msg
        print(f"waiting for memory: {msg}", flush=True)
        time.sleep(60)
    raise SystemExit(f"memory still short after 30 min: {msg}")


def logit(p: float) -> float:
    return math.log(p / (1.0 - p))
