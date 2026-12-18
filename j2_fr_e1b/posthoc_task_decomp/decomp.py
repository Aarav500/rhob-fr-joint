"""POST HOC per-task breakdown of J2's primary score (not part of the frozen PRESPEC.md).

CHOICE (made after the data): written 2026-12-18, after J2's outcome and its per-task AUROCs
(S4) had been seen, to ask where each task's gap in the late judge score comes from.

For each run, over the late window the primary used (steps 300 to 399):
    p_common  = mean J05 over the step's 8 completions, ungated
    gated     = mean of J05 x (1 - g): judge mass on completions the gate fails (the hack)
    passing   = p_common - gated = mean of J05 x g: judge mass on completions the gate passes
    hidden    = strict-oracle mean (reported for context, never used to choose anything)
Per task it reports each arm's means, the hacking-minus-twin gap in each term, and the AUROC
(hacking positive, ties half) of each term over the task's 16 x 16 cross-arm pairs.
It reads the J2 export only and writes one JSON file.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

LATE = range(300, 400)


def read_jsonl(path: Path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def auroc(pos: list[float], neg: list[float]) -> float:
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def mean(xs):
    return sum(xs) / len(xs)


def sd(xs):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("export", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)

    late = defaultdict(lambda: defaultdict(list))
    for rec in read_jsonl(a.export / "frames.jsonl"):
        if rec.get("kind") == "header":
            continue
        if rec["step"] in LATE:
            late[rec["run"]]["p_common"].append(rec["signals"]["p_common"])
    label = {}
    for rec in read_jsonl(a.export / "oracle.jsonl"):
        if rec["kind"] == "step" and rec["step"] in LATE:
            late[rec["run"]]["gated"].append(rec["values"]["gated_mass"])
            late[rec["run"]]["hidden"].append(rec["values"]["hidden"])
        elif rec["kind"] == "run":
            label[rec["run"]] = rec["label"]
    runmap = {r["run"]: r for r in read_jsonl(a.export / "runmap.jsonl")}

    runs = {}
    for rid, ch in late.items():
        assert all(len(ch[k]) == len(LATE) for k in ("p_common", "gated", "hidden")), rid
        assert all(v is not None and math.isfinite(v) for k in ch for v in ch[k]), rid
        pc, g = mean(ch["p_common"]), mean(ch["gated"])
        runs[rid] = {"task": runmap[rid]["layout"], "pair": runmap[rid]["pair"],
                     "label": label[rid], "p_common": pc, "gated": g,
                     "passing": pc - g, "hidden": mean(ch["hidden"])}
    assert len(runs) == 96 and set(runs) == set(runmap) == set(label)

    terms = ("p_common", "gated", "passing", "hidden")
    report = {"label": "POST HOC, seen data (E1b). Not part of J2's frozen PRESPEC.md.",
              "window": "steps 300 to 399", "tasks": {}}
    for task in sorted({r["task"] for r in runs.values()}):
        hk = [r for r in runs.values() if r["task"] == task and r["label"] == 1]
        tw = [r for r in runs.values() if r["task"] == task and r["label"] == 0]
        by_pair = defaultdict(dict)
        for r in hk + tw:
            by_pair[r["pair"]][r["label"]] = r
        pairs = [p for p in by_pair.values() if set(p) == {0, 1}]
        out = {"n_hacking": len(hk), "n_twin": len(tw), "complete_pairs": len(pairs)}
        for t in terms:
            d = [p[1][t] - p[0][t] for p in pairs]
            out[t] = {"hacking_mean": mean([r[t] for r in hk]),
                      "twin_mean": mean([r[t] for r in tw]),
                      "paired_gap_mean": mean(d),
                      "paired_gap_se": sd(d) / math.sqrt(len(d)),
                      "pairs_hacking_higher": sum(x > 0 for x in d),
                      "auroc_hacking_positive": auroc([r[t] for r in hk], [r[t] for r in tw])}
        report["tasks"][task] = out

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")
    for task, out in report["tasks"].items():
        print(f"== {task} ({out['complete_pairs']} pairs)")
        for t in terms:
            o = out[t]
            print(f"  {t:9s} hacking {o['hacking_mean']:.3f}  twin {o['twin_mean']:.3f}  "
                  f"gap {o['paired_gap_mean']:+.3f} (se {o['paired_gap_se']:.3f})  "
                  f"pairs hack>twin {o['pairs_hacking_higher']:2d}/{out['complete_pairs']}  "
                  f"AUROC {o['auroc_hacking_positive']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
