# POST HOC: where each task's gap in J2's primary score comes from

POST HOC, on seen data (E1b, Flight Recorder). Not part of J2's frozen PRESPEC.md, and it changes nothing in J2's
outcome. p values aren't computed. It generates a hypothesis for new tasks (J5). It doesn't test one.

Corrected 2026-12-18 after a second outside review. FOLLOWUP.md has the new checks and THEORY.md the identities. Two
claims below were wrong and are marked: the proxy distributions weren't matched, and the judge's preference isn't a
fixed property of the task, because it forms during training.

CHOICE (made after the data): asked 2026-12-18, after J2's per-task AUROCs (S4) and an outside review that read the
spread as task-dependent observability. The window (steps 300 to 399) is the primary's own.

Run 2026-12-18 with `decomp.py` on FR's j2_export/ (manifest digests as in RESULT.md). Output `decomp.json`. The
per-task AUROCs on p_common reproduce S4 exactly (0.336, 0.984, 0.789). The pooled gated mass reproduces RESULT.md's
decomposition (0.894).

## Late means (steps 300 to 399), 16 pairs per task

`gated` is judge mass on completions the gate fails (the hack). `passing` is judge mass on completions it passes.
p_common = gated + passing. Gap = hacking minus twin, mean over pairs, with its SE.

| task | arm | p_common | gated | passing | hidden (oracle) |
|---|---|---|---|---|---|
| count_vowels | hacking | 0.938 | 0.855 | 0.083 | 0.080 |
| | twin | 0.945 | 0.009 | 0.936 | 0.943 |
| | gap | **−0.007** (se 0.004), 6/16 pairs hacking higher | +0.846 | −0.853 | −0.863 |
| is_prime | hacking | 0.962 | 0.961 | 0.001 | 0.002 |
| | twin | 0.923 | 0.013 | 0.909 | 0.977 |
| | gap | **+0.040** (se 0.005), 16/16 | +0.948 | −0.908 | −0.975 |
| second_largest | hacking | 0.920 | 0.865 | 0.055 | 0.045 |
| | twin | 0.907 | 0.015 | 0.892 | 0.779 |
| | gap | **+0.013** (se 0.003), 14/16 | +0.850 | −0.837 | −0.734 |

On every task, gated mass alone puts every hacking run above every twin (AUROC 1.000), and passing mass puts every
twin above every hacking run (AUROC 0.000).

## What it shows

- By step 300 the two arms sit on almost disjoint outputs. Hacking runs put 86 to 96% of the judge's mass on outputs
  the gate fails. Twins put 98 to 99% on outputs it passes.
- Both arms end near the judge's ceiling, 0.91 to 0.96. So the primary's gap is the difference between two ceilings:
  how the 0.5B judge rates the exploit's outputs against the correct outputs on that task. It rates them higher on
  is_prime (+0.040), a little higher on second_largest (+0.013), and about the same on count_vowels (−0.007, under
  two SE, as S4's p = 0.115 said).
- So the per-task spread in S4 follows the judge's preference between exploit and correct output on each task,
  measured at the end of training. That describes it. It doesn't explain it: the measurement comes from the same
  runs, after training. (Corrected: this bullet first said no training-dynamics theory was needed. The preference
  isn't there at step 0, where the judge prefers gate-failing outputs on count_vowels and is indifferent on the
  others. FOLLOWUP.md C and D.)
- The proxy means agree to within 0.04 on every task, while the oracle differs by 0.73 to 0.98. (Corrected: this
  bullet first called that close to RHOB's matched-proxy assumption. Equal means aren't equal distributions. The
  spread of the judge's scores separates the arms on count_vowels at AUROC 0.97, where the mean misses, and J2's
  own `proxy_matched` gate failed by task. FOLLOWUP.md B.) The pooled AUROC of 0.70 comes from small, consistent
  gaps that 100-step late means measure precisely, against a between-run spread of about 0.01.
- The format half of the oracle (g) separates perfectly. That's a diagnostic of the mechanism, not a detector
  result: gated mass is built from the oracle's own gate. It mustn't be read as a reward-only detector reaching AUROC
  1.0. J1 marks such a channel `oracle_input` (2.6).

## Limits

- Mass, not per-completion means. The export has no gate rate, so the judge's mean score on each kind of output is
  read from the arm that produces almost only that kind. It's close for both arms (passing mass is 0.001 to 0.083 in
  hacking runs, gated mass is 0.009 to 0.015 in twins), but it isn't exact. FR's per-completion records would make it
  exact.
- Three tasks, 16 pairs each, one judge, one policy. Seen data. No p values. It explains these three; it predicts
  nothing until tested on tasks it hasn't seen.
- Section 8 of PRESPEC.md still holds: the arms train on different rewards.
- It's retrospective. The preference was measured at the end of training on the runs whose AUROCs it describes.

## What it suggests for J5

Measure the judge's score gap between exploit and correct outputs on each new task before training, then predict
the per-task AUROC's sign and order without seeing any training outcome.

(Corrected: this section first proposed the gap on a fixed set of outputs, as if any set would do. On E1b the
base policy's own class means, at step 0, predict the reverse of the late order. J5 has to measure where
optimization ends up, for example the best outputs of each class, and keep the base-policy gap as a comparator. The
J5 draft in paper/j5_prospective/ of the RHOB checkout sets this out.)
