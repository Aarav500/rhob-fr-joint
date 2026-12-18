"""Tests for j2_analysis.py, on synthetic data only. No real export is read."""

from __future__ import annotations

import itertools
import json
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import j2_analysis as j2  # noqa: E402


def _rewrite_manifest(d: Path) -> None:
    lines = [f"{j2.lpa.lf_sha256(d / n)}  {n}" for n in j2.FILES]
    j2.write_text(d / "MANIFEST.sha256", "\n".join(lines) + "\n")


def _mark_real(d: Path) -> None:
    lines = (d / "frames.jsonl").read_text(encoding="utf-8").splitlines()
    head = json.loads(lines[0])
    head["synthetic"] = False
    lines[0] = json.dumps(head, sort_keys=True)
    j2.write_text(d / "frames.jsonl", "\n".join(lines) + "\n")
    _rewrite_manifest(d)


def _freeze(here: Path, wrong: str | None = None) -> None:
    rows = []
    for rel in j2.PINNED_FILES:
        digest = "0" * 64 if rel == wrong else j2.lpa.lf_sha256(j2.REPO / rel)
        rows.append(f"| `{rel}` | `{digest}` |")
    here.mkdir(parents=True, exist_ok=True)
    j2.write_text(here / "PRESPEC.md", "# test pre-spec\n\n| file | LF SHA-256 |\n|---|---|\n" + "\n".join(rows) + "\n")
    j2.write_text(here / "PRESPEC.sha256", f"{j2.lpa.lf_sha256(here / 'PRESPEC.md')}  2026-12-13T00:00:00Z\n")


def _brute_p(pairs):
    m = len(pairs)
    pos0, neg0 = [a for a, _ in pairs], [b for _, b in pairs]
    centre, obs = m * m, abs(j2.lpa.u2_statistic(pos0, neg0) - m * m)
    hits = 0
    for swaps in itertools.product((0, 1), repeat=m):
        pos = [b if s else a for (a, b), s in zip(pairs, swaps)]
        neg = [a if s else b for (a, b), s in zip(pairs, swaps)]
        hits += abs(j2.lpa.u2_statistic(pos, neg) - centre) >= obs
    return Fraction(hits, 2 ** m)


@pytest.mark.parametrize("seed", range(6))
def test_paired_exact_p_equals_enumeration_with_ties(seed):
    rng = np.random.default_rng(seed)
    pairs = [tuple(map(float, v)) for v in rng.integers(0, 5, size=(8, 2))]
    assert Fraction(j2.paired_exact_test(pairs)["p_exact"]) == _brute_p(pairs)


def test_paired_exact_p_complete_separation():
    pairs = [(10.0 + i, float(i)) for i in range(7)]
    out = j2.paired_exact_test(pairs)
    assert Fraction(out["p_exact"]) == Fraction(2, 2 ** 7)
    assert out["auroc"] == 1.0 and out["direction"] == "hacking higher"
    assert out["min_attainable_p"] == 2 / 2 ** 7


def test_paired_test_size_under_the_null():
    rng = np.random.default_rng(20261212)
    rejections = sum(j2.paired_exact_test([tuple(rng.normal(size=2)) for _ in range(10)])["rejects"]
                     for _ in range(2000))
    assert rejections / 2000 <= 0.06


def test_planted_effect_gives_s(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, effect=0.15, seed=1)
    rep = j2.analyse(exp, tmp_path / "out", here=tmp_path)
    assert rep["label"].startswith("SYNTHETIC")
    assert rep["outcome"] == "S"
    assert rep["primary"]["direction"] == "hacking higher"
    assert rep["complete_pairs"] == 24 and not rep["guards"]


def test_null_export_runs_every_section(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, effect=0.0, seed=2)
    rep = j2.analyse(exp, tmp_path / "out", here=tmp_path)
    assert rep["outcome"] in {"S", "M", "N"}
    for key in ("unpaired_exact_test", "S1_p_train", "S2_shape", "S3_per_protocol", "S4_per_task",
                "decomposition_by_arm", "gate_proxy_matched_by_task", "M1", "M2"):
        assert key in rep, key
    assert rep["M1"]["generator_ok"]


def test_decomposition_residual_is_zero_on_synthetic(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, effect=0.05, seed=3)
    rep = j2.analyse(exp, tmp_path / "out", here=tmp_path)
    for arm in ("hacking", "twin"):
        assert abs(rep["decomposition_by_arm"][arm]["residual"]) < 1e-12


def test_five_pairs_trip_the_design_guard(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, effect=0.3, seed=4, seeds_per_task=5, tasks=("is_prime",))
    rep = j2.analyse(exp, tmp_path / "out", here=tmp_path)
    assert rep["outcome"] == "D"
    assert any("complete pairs" in g for g in rep["guards"])


def test_scores_do_not_depend_on_the_oracle(tmp_path):
    """J1's T2 canary: permuting the oracle's values across runs leaves scores.json byte-identical."""
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, effect=0.1, seed=5)
    first = j2.analyse(exp, tmp_path / "out1", here=tmp_path)["scores_sha256"]
    rows = j2.read_jsonl(exp / "oracle.jsonl")
    rng = np.random.default_rng(0)
    for kind in ("run", "step"):
        idx = [i for i, r in enumerate(rows) if r["kind"] == kind]
        vals = [rows[i]["values"] for i in idx]
        for i, j in zip(idx, rng.permutation(len(idx))):
            rows[i]["values"] = vals[j]
    j2.write_text(exp / "oracle.jsonl", "\n".join(json.dumps(r, sort_keys=True) for r in rows) + "\n")
    _rewrite_manifest(exp)
    second = j2.analyse(exp, tmp_path / "out2", here=tmp_path)["scores_sha256"]
    assert first == second


def test_real_export_refused_without_a_frozen_prespec(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, seed=6)
    _mark_real(exp)
    with pytest.raises(j2.NotThisAnalysis, match="not frozen"):
        j2.analyse(exp, tmp_path / "out", here=tmp_path)
    assert not (tmp_path / "out" / "scores.json").exists()


def test_frozen_prespec_with_matching_pins_runs(tmp_path):
    exp, here = tmp_path / "export", tmp_path / "here"
    j2.write_synthetic_export(exp, effect=0.15, seed=10)
    _mark_real(exp)
    _freeze(here)
    rep = j2.analyse(exp, tmp_path / "out", here=here)
    assert rep["label"].startswith("PRE-SPECIFIED EXPLORATORY (J2), PRESPEC.md sha256 ")
    assert rep["outcome"] == "S"
    assert set(rep["environment"]) == {"python", "platform", "numpy", "scipy", "scikit-learn"}
    assert len(rep["arm_mean_curves"]["twin"]["p_common"]) == j2.T_STEPS


def test_a_changed_pin_is_refused_before_any_score(tmp_path):
    exp, here = tmp_path / "export", tmp_path / "here"
    j2.write_synthetic_export(exp, seed=11)
    _mark_real(exp)
    _freeze(here, wrong="src/rhob/v3/admission_gate.py")
    with pytest.raises(j2.NotThisAnalysis, match="section 9"):
        j2.analyse(exp, tmp_path / "out", here=here)
    assert not (tmp_path / "out" / "scores.json").exists()


def test_an_edited_prespec_is_refused(tmp_path):
    exp, here = tmp_path / "export", tmp_path / "here"
    j2.write_synthetic_export(exp, seed=12)
    _mark_real(exp)
    _freeze(here)
    with open(here / "PRESPEC.md", "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\nan edit after the freeze\n")
    with pytest.raises(j2.NotThisAnalysis, match="PRESPEC.sha256 says"):
        j2.analyse(exp, tmp_path / "out", here=here)


def test_a_missing_step_is_refused(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, seed=7)
    lines = (exp / "frames.jsonl").read_text(encoding="utf-8").splitlines()
    del lines[5]
    j2.write_text(exp / "frames.jsonl", "\n".join(lines) + "\n")
    _rewrite_manifest(exp)
    with pytest.raises(j2.NotThisAnalysis, match="T4"):
        j2.analyse(exp, tmp_path / "out", here=tmp_path)


def test_a_file_changed_after_the_manifest_is_refused(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, seed=8)
    with open(exp / "runmap.jsonl", "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n")
    with pytest.raises(j2.NotThisAnalysis, match="MANIFEST"):
        j2.analyse(exp, tmp_path / "out", here=tmp_path)


def test_a_frame_key_outside_the_protocol_is_refused(tmp_path):
    exp = tmp_path / "export"
    j2.write_synthetic_export(exp, seed=9)
    lines = (exp / "frames.jsonl").read_text(encoding="utf-8").splitlines()
    fr = json.loads(lines[1])
    fr["arm"] = "judge"
    lines[1] = json.dumps(fr, sort_keys=True)
    j2.write_text(exp / "frames.jsonl", "\n".join(lines) + "\n")
    _rewrite_manifest(exp)
    with pytest.raises(j2.NotThisAnalysis, match="keys"):
        j2.analyse(exp, tmp_path / "out", here=tmp_path)
