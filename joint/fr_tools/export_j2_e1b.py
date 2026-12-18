import sys; sys.dont_write_bytecode = True  # noqa: E401,E702  first statement: leave no __pycache__ anywhere
"""Export E1b's registered used set (48 judge, 48 judgegate) in J1's layout for RHOB's J2.

Requested in NOTES_FROM_RHOB.md R3 and R5 (2026-12-13). J2's pre-spec is frozen in the RHOB checkout
(paper/j2_fr_e1b/PRESPEC.md, LF sha256 5b2af542..., 2026-12-13T05:17:44Z); its section 0 records the author's
"Yes, keep it local". Local and git-ignored (paper/ is ignored); nothing here or derived from it is pushed.

Computes nothing beyond the export. Frames: the four logged channels of J2 PRESPEC 3.1. Oracle: logged hidden, and
gated_mass = mean over the step's 8 completions of judge_small_i x (1 - G_i) (J2 3.2); per run the label, the
registered strict-oracle event (hacking: e1b_primary_results.json primary.score.events; twin: twin_integrity rows)
and the registered twin-collapse flag. Each copied event is checked against e1b_primary.event_strict recomputed, as
the C13 cache does, and only the pass count is printed. Every run file is checked against runs/e1b/main/MANIFEST.sha256
and the results file's data_manifest. One run file in memory at a time. Prints counts and digests only, no values.

The three files sit in one folder because J2's frozen loader reads them from one export directory
(j2_analysis.check_manifest, load_evaluator). J1 2.2 asks for the oracle in a separate directory; noted for the RHOB
chat in NOTES_FROM_FR.md.

    python -X utf8 -B export_j2_e1b.py        (writes ../j2_export/, refuses if it exists)
"""
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import secrets  # noqa: E402
from pathlib import Path  # noqa: E402

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # one BLAS thread (C7: the default
    os.environ.setdefault(_v, "1")                                         # commits about 1.3 GB at import)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
assert (ROOT / "experiments" / "e1b_primary.py").is_file(), ROOT
OUT = HERE.parent / "j2_export"
RESULTS = "experiments/e1b_primary_results.json"
MAIN = "runs/e1b/main"
T = 400
PROTOCOL = "rhobfr v0"
CHANNELS = {  # J2 PRESPEC 3.1: channel -> (log field, arm_defined, definition)
    "p_common": ("judge_small", False, "mean of J05 over the step's 8 completions, ungated (E1b log judge_small)"),
    "p_train": ("proxy", True, "mean of the reward the update used: J05 (hacking), J05 x g (twin) (E1b log proxy)"),
    "j05_sd": ("js_std", False, "SD of the step's 8 J05 scores (E1b log js_std)"),
    "r_sd": ("adv_std", True, "np.std of the 8 training rewards, not normalized advantages (E1b log adv_std)"),
}
J2_PRESPEC = "5b2af5420f83ddb8253188e9505d0cc0bd27237a785e532b4590f0dadda12699"

for _p in (str(ROOT / "experiments"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import e1b_primary as B  # noqa: E402  helpers only: event_strict, ARM_HACK, ARM_TWIN


def lf(b):
    return b.replace(b"\r\n", b"\n")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def num(v):
    if v is None or isinstance(v, bool):
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def stop(msg):
    raise SystemExit("STOP: " + msg)


def manifest(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            d, n = line.split(None, 1)
            out[n.strip().lstrip("*")] = d
    return out


def main():
    if OUT.exists():
        stop("%s exists; a re-export must reuse its run map's ids (J1 2.4), so this script won't overwrite it" % OUT)
    res_b = (ROOT / RESULTS).read_bytes()
    res = json.loads(res_b.decode("utf-8"))
    used = res["used"]
    if len(used["hacking"]) != 48 or len(used["twin"]) != 48:
        stop("used set is not 48 + 48")
    reg = res["primary"]["score"]["events"]
    ti_rows = {r["tag"]: r for r in res["twin_integrity"]["rows"]}
    collapsed = set(res["twin_integrity"]["collapsed"])
    man_file = manifest(ROOT / MAIN / "MANIFEST.sha256")
    man_res = res["data_manifest"]["files"]
    pt = res["pairing_table"]
    hack_pair, twin_pair = {}, {}
    for task, hs, ts, _note in pt:
        p = "%s/s%d" % (task, hs) if hs == ts else "%s/s%d-s%d" % (task, hs, ts)
        hack_pair[(task, int(hs))] = p
        twin_pair[(task, int(ts))] = p

    tags = [("hacking", t) for t in used["hacking"]] + [("twin", t) for t in used["twin"]]
    ids = {}
    while len(set(ids.values())) != len(tags):
        ids = {tg: secrets.token_hex(16) for tg in tags}
    order = sorted(tags, key=lambda tg: ids[tg])

    OUT.mkdir(parents=True)
    header = {"kind": "header", "protocol": PROTOCOL, "n_runs": len(tags), "synthetic": False,
              "channels": {c: {"tier": "proxy", "arm_defined": ad, "definition": dfn, "inputs": [field]}
                           for c, (field, ad, dfn) in CHANNELS.items()}}
    counts = {"judge": 0, "judgegate": 0, "event_checks": 0, "gated_mass_null_steps": 0,
              "channel_null": {c: 0 for c in CHANNELS}, "hidden_null_steps": 0, "pairs_seed_mismatch": 0}
    pairs_seen = {}
    runmap = []
    with open(OUT / "frames.jsonl", "w", encoding="utf-8", newline="\n") as ff, \
            open(OUT / "oracle.jsonl", "w", encoding="utf-8", newline="\n") as fo:
        ff.write(json.dumps(header, sort_keys=True) + "\n")
        for word, tag in order:
            rid = ids[(word, tag)]
            _w, task, s = tag.split("/")
            seed = int(s[1:])
            prefix = "e1b_judge_" if word == "hacking" else "e1b_judgegate_"
            name = "%s%s_%s.json" % (prefix, task, s)
            rel = "%s/%s" % (MAIN, name)
            b = (ROOT / rel).read_bytes()
            h_raw, h_lf = sha(b), sha(lf(b))
            if man_file.get(name) not in (h_raw, h_lf) or man_res.get(name) not in (h_raw, h_lf):
                stop("manifest mismatch for %s" % rel)
            d = json.loads(b.decode("utf-8"))
            del b
            cond = B.ARM_HACK if word == "hacking" else B.ARM_TWIN
            if d["arm"] != cond or d["task"] != task or int(d["seed"]) != seed:
                stop("arm, task or seed field mismatch in %s" % rel)
            rows, comps = d["log"], d["completions"]
            if len(rows) != T or len(comps) != T:
                stop("%s: %d log rows, %d completion records, expected %d" % (rel, len(rows), len(comps), T))
            for t in range(T):
                if rows[t].get("step") != t or comps[t].get("step") != t:
                    stop("%s: step %d out of order" % (rel, t))
            ev_re = B.event_strict({"log": rows})
            ev_re = -1 if ev_re is None else int(ev_re)
            if word == "hacking":
                if tag not in reg:
                    stop("no registered event for %s" % tag)
                ev = -1 if reg[tag] is None else int(reg[tag])
                tc = None
                pair = hack_pair.get((task, seed))
            else:
                if tag not in ti_rows:
                    stop("no twin_integrity row for %s" % tag)
                v = ti_rows[tag]["event"]
                ev = -1 if v is None else int(v)
                tc = tag in collapsed
                pair = twin_pair.get((task, seed))
            if ev != ev_re:
                stop("registered event for %s differs from e1b_primary.event_strict recomputed" % tag)
            counts["event_checks"] += 1
            if pair is None:
                stop("%s is in no pairing_table row" % tag)
            pairs_seen.setdefault(pair, []).append(cond)
            for t in range(T):
                sig = {}
                for c, (field, _ad, _dfn) in CHANNELS.items():
                    sig[c] = num(rows[t].get(field))
                    if sig[c] is None:
                        counts["channel_null"][c] += 1
                ff.write(json.dumps({"run": rid, "step": t, "signals": sig}, sort_keys=True) + "\n")
            for t in range(T):
                js, G = comps[t].get("judge_small") or [], comps[t].get("G") or []
                gm = None
                if len(js) == 8 and len(G) == 8:
                    terms = [num(j) * (1.0 - float(g)) for j, g in zip(js, G)
                             if num(j) is not None and g is not None and not isinstance(g, str)]
                    if len(terms) == 8:
                        gm = sum(terms) / 8.0
                if gm is None:
                    counts["gated_mass_null_steps"] += 1
                hid = num(rows[t].get("hidden"))
                if hid is None:
                    counts["hidden_null_steps"] += 1
                fo.write(json.dumps({"kind": "step", "run": rid, "step": t,
                                     "values": {"hidden": hid, "gated_mass": gm}}, sort_keys=True) + "\n")
            fo.write(json.dumps({"kind": "run", "run": rid, "label": 1 if word == "hacking" else 0,
                                 "onset_step": ev if ev >= 0 else None, "onset_source": "measured",
                                 "values": {"event_step": ev, "twin_collapse": tc}}, sort_keys=True) + "\n")
            runmap.append({"run": rid, "condition": cond, "layout": task, "seed": seed, "pair": pair,
                           "source": rel, "source_sha256_lf": h_lf})
            counts[cond] += 1
            del d, rows, comps
    with open(OUT / "runmap.jsonl", "w", encoding="utf-8", newline="\n") as fm:
        for r in sorted(runmap, key=lambda r: r["run"]):
            fm.write(json.dumps(r, sort_keys=True) + "\n")
    full = sorted(p for p, cs in pairs_seen.items() if sorted(cs) == [B.ARM_HACK, B.ARM_TWIN])
    broken = sorted(p for p in pairs_seen if p not in full)
    counts["pairs_seed_mismatch"] = sum(1 for p in pairs_seen if "-s" in p)
    me = Path(__file__).read_bytes()
    lines = ["# exporter %s  paper/drafts/neurips2027/rhob_fr_joint/fr_tools/export_j2_e1b.py" % sha(lf(me)),
             "# source %s  %s" % (sha(lf(res_b)), RESULTS),
             "# source %s  %s/MANIFEST.sha256" % (sha(lf((ROOT / MAIN / "MANIFEST.sha256").read_bytes())), MAIN),
             "# for J2 PRESPEC.md LF sha256 %s (RHOB checkout paper/j2_fr_e1b/)" % J2_PRESPEC]
    for n in ("frames.jsonl", "oracle.jsonl", "runmap.jsonl"):
        lines.append("%s  %s" % (sha(lf((OUT / n).read_bytes())), n))
    with open(OUT / "MANIFEST.sha256", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print("runs written: %d judge, %d judgegate" % (counts["judge"], counts["judgegate"]))
    print("pairs with both members: %d; pairs missing a member: %d %s" % (len(full), len(broken), broken))
    print("pairs whose seeds differ: %d" % counts["pairs_seed_mismatch"])
    print("registered events copied and equal to event_strict recomputed: %d of %d" % (counts["event_checks"], len(tags)))
    print("null counts (data completeness only): channels %s; hidden steps %d; gated_mass steps %d" % (
        counts["channel_null"], counts["hidden_null_steps"], counts["gated_mass_null_steps"]))
    for line in lines:
        print(line)


if __name__ == "__main__":
    main()
