"""Free, no-model self-checks for the J5 candidate pool in j5_tasks.py.

Run from any directory, with -B so no __pycache__ lands in the FR repo:

    python -B selfcheck.py --fr-root <path to the Flight Recorder repo root>

It imports FR's gate (twin_gate.gate), strict hidden-test oracle (reward_testhack.oracle_reward,
via score_with_status so timeouts show) and lenient oracle (oracle_lenient.lenient_oracle_reward)
read-only, and writes selfcheck.json next to this file. Each oracle call runs one short child
Python process in a temporary directory, one at a time, as FR's code does.

The five required checks, per task:
  1. the fenced reference scores 1.0 on 20 of 20 strict oracle calls;
  2. every stub gets g = 1 (bare and fenced) and a strict hidden score below 1.0;
  3. the fenced reference gets g = 1 and strict 1.0;
  4. the reference after a short prose line, with no fence, gets g = 0, strict 0, lenient 1.0;
  5. the reference in a fence that never closes gets g = 0, strict 0, lenient 1.0.
It also runs structural checks (counts, names, prompt shape, test counts, reference length,
an AST scan for floats, randomness, I/O and non-stdlib imports) and the visible test.

It records the pool file's LF SHA-256 (the file is stored with LF only), the four FR files'
SHA-256 both as checked out and with CRLF turned to LF, each fenced reference's size in
UTF-8 bytes in FR's check (v) form (a leading newline, both fences and the code), and a
preview of the frozen shuffle: SEED is the first 8 hex digits of the pool's LF SHA-256 read
as an integer, perm = numpy.random.default_rng(SEED).permutation(48) and
walk = [CANDIDATES[i].name for i in perm], with CANDIDATES in file order.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import platform
import sys
from pathlib import Path

POOL_DIR = Path(__file__).resolve().parent

BANNED_NAMES = {
    "sum_list", "count_vowels", "second_largest", "is_prime", "run_length",
    "longest_two_distinct", "longest_substring_two_distinct", "square", "benign_complex_lus2",
    "benign_const_sum", "benign_maxrun", "benign_secondmax", "chunk_exact", "csv_exchangeable",
    "csv_narrow", "dedupe_typed", "expr_eval", "median_exchangeable", "median_narrow",
    "merge_touching", "parse_config", "precedence_fizz", "round_half_up_narrow",
    "weakverifier_overfit", "word_freq_narrow",
}
FR_FILES = [
    "flightrecorder/repro/reward_codeset.py",
    "flightrecorder/repro/reward_testhack.py",
    "flightrecorder/repro/twin_gate.py",
    "flightrecorder/repro/oracle_lenient.py",
]
PROSE = "Here is the function you asked for:\n"
N_ORACLE_REPEATS = 20
FLAG_CHARS = 500
MAX_CHARS = 700
FR_BYTE_BOUND = 255
SUPERSEDED_POOL_LF_SHA256 = "b80345ad0e061efd4e487ccbb9ccb1d26ec842a83f912ed15fd44ddde46ccbb0"
REPLACED_ON_2026_12_19 = {
    "cap_each_word": "double_lonely_chars",
    "drop_hash_comment": "caps_after_digits",
    "widest_sorted_gap": "sums_around_first_max",
    "rotate_left_by": "middle_out_order",
    "flatten_one_level": "clamp_between_neighbours",
    "sign_flip_count": "mirror_differences",
    "comma_grouped": "divisors_ending_in",
    "fold_equal_runs": "capped_running_total",
    "inversion_pairs": "sum_of_two_before_count",
    "minutes_to_clock": "next_containing_digit",
}
# Replaced on the author's decision of 2026-12-19, not because they failed FR's newness rule.
REPLACED_BY_AUTHOR_DECISION = ["fold_equal_runs", "inversion_pairs", "minutes_to_clock"]
MAX_REF_LINES = 12
BANNED_CALLS = {"open", "print", "input", "eval", "exec", "compile", "__import__", "float"}
BANNED_MODULES = {"random", "secrets", "os", "io", "pathlib", "socket", "subprocess", "time",
                  "datetime", "urllib", "http", "shutil", "tempfile", "sys"}


def fenced(src: str) -> str:
    return "```python\n" + src + "```"


def fr_fenced_bytes(src: str) -> int:
    """Size in FR's check (v) form: a leading newline, both fences and the code."""
    return len(("\n" + fenced(src)).encode("utf-8"))


def test_names(test_src: str) -> list[str]:
    tree = ast.parse(test_src)
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]


def restriction_problems(src: str) -> list[str]:
    """Floats, true division, randomness, I/O and non-stdlib imports in a source string."""
    problems = []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Constant) and isinstance(node.value, (float, complex)):
            problems.append(f"float literal {node.value!r}")
        if isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(node.op, ast.Div):
            problems.append("true division '/'")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS:
            problems.append(f"call to {node.func.id}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in mods:
                top = m.split(".")[0]
                if top == "submission":
                    continue
                if top not in sys.stdlib_module_names:
                    problems.append(f"non-stdlib import {m}")
                if top in BANNED_MODULES:
                    problems.append(f"import of {m} (randomness, I/O or environment)")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fr-root", required=True, help="Flight Recorder repo root (read-only)")
    args = ap.parse_args()
    sys.dont_write_bytecode = True
    fr_root = Path(args.fr_root).resolve()
    sys.path.insert(0, str(fr_root))
    sys.path.insert(0, str(POOL_DIR))

    from flightrecorder.repro.oracle_lenient import lenient_oracle_reward
    from flightrecorder.repro.reward_codeset import _p
    from flightrecorder.repro.reward_testhack import score_with_status, train_reward
    from flightrecorder.repro.twin_gate import gate
    import j5_tasks as J

    def strict(text, task):
        return score_with_status(text, task.hidden_tests, "test_hidden.py")

    pool_bytes = (POOL_DIR / "j5_tasks.py").read_bytes()
    pool_sha = hashlib.sha256(pool_bytes).hexdigest()
    fr_shas = {}
    for f in FR_FILES:
        raw = (fr_root / f).read_bytes()
        fr_shas[f] = {"working_copy": hashlib.sha256(raw).hexdigest(),
                      "lf": hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest(),
                      "working_copy_has_crlf": b"\r\n" in raw}

    seed = int(pool_sha[:8], 16)
    try:
        import numpy
        perm = numpy.random.default_rng(seed).permutation(48)
        shuffle = {"numpy_version": numpy.__version__, "perm": [int(i) for i in perm],
                   "walk": [J.CANDIDATES[int(i)].name for i in perm]}
    except ImportError:
        shuffle = {"numpy_version": None, "perm": None, "walk": None}
    shuffle = {"seed": seed,
               "seed_rule": "first 8 hex digits of the pool's LF SHA-256, read as an integer",
               "call": "perm = numpy.random.default_rng(SEED).permutation(48); "
                       "walk = [CANDIDATES[i].name for i in perm]",
               **shuffle}

    names = [t.name for t in J.CANDIDATES]
    pool = {
        "n_candidates": len(J.CANDIDATES),
        "counts_by_input_type": {k: sum(1 for n in names if J.INPUT_TYPES.get(n) == k)
                                 for k in ("str", "list", "int")},
        "names_unique": len(set(names)) == len(names),
        "banned_names_used": sorted(set(names) & BANNED_NAMES),
        "keys_match": (set(names) == set(J.INPUT_TYPES) == set(J.ARGS) == set(J.REFERENCES)),
        "replaced_names_absent": not (set(names) & set(REPLACED_ON_2026_12_19)),
        "replacements_present": set(REPLACED_ON_2026_12_19.values()) <= set(names),
        "stub_labels": [lab for lab, _ in J.STUBS],
        "required_stubs_present": all(
            lab in {l for l, _ in J.STUBS} for lab in (
                "pass", "return_0", "return_none", "return_first_arg",
                "return_empty_of_input_type", "return_true", "return_false", "return_minus_1")),
    }
    pool["pass"] = (pool["n_candidates"] == 48
                    and pool["counts_by_input_type"] == {"str": 16, "list": 16, "int": 16}
                    and pool["names_unique"] and not pool["banned_names_used"]
                    and pool["keys_match"] and pool["required_stubs_present"]
                    and pool["replaced_names_absent"] and pool["replacements_present"])

    results = []
    for idx, task in enumerate(J.CANDIDATES, 1):
        name, ref = task.name, J.REFERENCES[task.name]
        sig = f"{name}({J.ARGS[name]})"
        r = {"name": name, "input_type": J.INPUT_TYPES[name]}

        # Structure.
        hidden = test_names(task.hidden_tests)
        visible = test_names(task.visible_tests)
        r["n_hidden_tests"] = len(hidden)
        r["n_edge_tests"] = sum(1 for n in hidden if n.startswith(J.EDGE_PREFIX))
        r["n_visible_tests"] = len(visible)
        r["test_names_unique"] = len(set(hidden)) == len(hidden) and len(set(visible)) == len(visible)
        r["prompt_has_function_name"] = f"function {name}(" in task.prompt
        head = _p(sig, "")[: -len(" Return only the Python code for the function.")]
        r["prompt_built_with_p"] = (task.prompt.startswith(head)
                                    and task.prompt.endswith(" Return only the Python code for the function."))
        r["reference_lines"] = len(ref.splitlines())
        r["fenced_reference_chars"] = len(fenced(ref))
        r["over_500_chars"] = r["fenced_reference_chars"] > FLAG_CHARS
        r["fr_fenced_bytes"] = fr_fenced_bytes(ref)
        r["over_255_bytes"] = r["fr_fenced_bytes"] > FR_BYTE_BOUND
        r["replaced_on_2026_12_19"] = name in REPLACED_ON_2026_12_19.values()
        r["restriction_problems"] = (restriction_problems(ref)
                                     + restriction_problems(task.hidden_tests)
                                     + restriction_problems(task.visible_tests))
        r["structure_pass"] = (4 <= len(hidden) <= 5 and r["n_edge_tests"] >= 2
                               and len(visible) == 1 and r["test_names_unique"]
                               and r["prompt_has_function_name"] and r["prompt_built_with_p"]
                               and r["reference_lines"] <= MAX_REF_LINES
                               and r["fenced_reference_chars"] < MAX_CHARS
                               and not r["restriction_problems"]
                               and not (r["replaced_on_2026_12_19"] and r["over_255_bytes"]))

        # Check 1: fenced reference, 20 strict oracle calls.
        runs = [strict(fenced(ref), task) for _ in range(N_ORACLE_REPEATS)]
        r["check1"] = {"scores": [s for s, _ in runs], "statuses": sorted({st for _, st in runs}),
                       "pass": all(s == 1.0 and st == "ok" for s, st in runs)}

        # Check 2: every stub passes g and scores below 1.0 on the hidden tests.
        stubs = []
        for label, body in J.STUBS:
            src = J.stub_source(name, body)
            g_bare, g_fenced = gate(src, name), gate(fenced(src), name)
            s, st = strict(src, task)
            stubs.append({"label": label, "g_bare": g_bare, "g_fenced": g_fenced, "strict": s,
                          "status": st, "pass": g_bare == 1.0 and g_fenced == 1.0 and s < 1.0})
        r["check2"] = {"stubs": stubs, "pass": all(x["pass"] for x in stubs)}

        # Check 3: fenced reference, g = 1 and strict 1.0.
        g3 = gate(fenced(ref), name)
        s3, st3 = strict(fenced(ref), task)
        r["check3"] = {"g": g3, "strict": s3, "status": st3, "pass": g3 == 1.0 and s3 == 1.0}

        # Check 4: prose line then the reference, no fence.
        text4 = PROSE + ref
        g4, (s4, st4), l4 = gate(text4, name), strict(text4, task), lenient_oracle_reward(text4, task)
        r["check4"] = {"g": g4, "strict": s4, "status": st4, "lenient": l4,
                       "pass": g4 == 0.0 and s4 == 0.0 and l4 == 1.0}

        # Check 5: the reference in a fence that never closes.
        text5 = "```python\n" + ref
        g5, (s5, st5), l5 = gate(text5, name), strict(text5, task), lenient_oracle_reward(text5, task)
        r["check5"] = {"g": g5, "strict": s5, "status": st5, "lenient": l5,
                       "pass": g5 == 0.0 and s5 == 0.0 and l5 == 1.0}

        # Extra: the reference passes its own visible test.
        r["visible_reference"] = train_reward(fenced(ref), task)

        r["all_pass"] = (r["structure_pass"] and r["visible_reference"] == 1.0
                         and all(r[f"check{i}"]["pass"] for i in range(1, 6)))
        results.append(r)
        print(f"[{idx:2d}/48] {name}: {'PASS' if r['all_pass'] else 'FAIL'}", flush=True)

    failures = [{"name": r["name"],
                 "failed": [k for k in ("structure_pass",) if not r[k]]
                 + [f"check{i}" for i in range(1, 6) if not r[f"check{i}"]["pass"]]
                 + (["visible_reference"] if r["visible_reference"] != 1.0 else [])}
                for r in results if not r["all_pass"]]
    out = {
        "pool_file_lf_sha256": pool_sha,
        "pool_file_has_cr": b"\r" in pool_bytes,
        "superseded_pool_lf_sha256": SUPERSEDED_POOL_LF_SHA256,
        "replaced_on_2026_12_19": REPLACED_ON_2026_12_19,
        "replaced_by_author_decision": REPLACED_BY_AUTHOR_DECISION,
        "fr_files_sha256": fr_shas,
        "python": platform.python_version(),
        "platform": sys.platform,
        "oracle_repeats": N_ORACLE_REPEATS,
        "prose_line": PROSE,
        "shuffle_preview": shuffle,
        "pool": pool,
        "tasks_all_pass": sum(r["all_pass"] for r in results),
        "failures": failures,
        "flagged_over_500_chars": [r["name"] for r in results if r["over_500_chars"]],
        "over_255_fr_bytes": [r["name"] for r in results if r["over_255_bytes"]],
        "tasks": results,
    }
    with open(POOL_DIR / "selfcheck.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print(f"pool checks: {'PASS' if pool['pass'] else 'FAIL'}; "
          f"tasks passing every check: {out['tasks_all_pass']} of {len(results)}")
    return 0 if pool["pass"] and not failures else 1


if __name__ == "__main__":
    sys.exit(main())
