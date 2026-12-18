# POST HOC follow-up: the second outside review's checks

POST HOC, seen data (E1b, Flight Recorder). Not part of J2's frozen PRESPEC.md, and it changes nothing in J2's
outcome. No p values. Script `followup.py`, output `followup.json`, run 2026-12-18 on FR's j2_export/ only.

CHOICE (made after the data): each check below answers a point the second review raised after reading NOTE.md. The
review asked for these points: does the mean decide the AUROC, are the proxy distributions matched beyond their
means, and does the judge's preference exist before training. The step-0 check was chosen because it's the only
part of E1b that was measured before any update. Nothing was tuned on its result.

## A. Mean versus AUROC (run level, steps 300 to 399)

| task | gap (H − L) | SD hacking | SD twin | AUROC observed | binormal Φ(gap / √(SD²+SD²)) |
|---|---|---|---|---|---|
| count_vowels | −0.0070 | 0.0137 | 0.0094 | 0.336 | 0.336 |
| is_prime | +0.0396 | 0.0074 | 0.0188 | 0.984 | 0.975 |
| second_largest | +0.0132 | 0.0121 | 0.0134 | 0.789 | 0.768 |

The review is right that a mean gap alone doesn't fix an AUROC. Here the gap divided by the between-run spread does,
to within 0.02. That's a check that the run-level scores are close to normal, not a prediction: it uses the outcomes.
It also says what a prediction would need: the gap and the between-run spread, which isn't measurable before
training.

## B. The proxy distributions aren't matched beyond their means

Two proxy-tier features of the late window that aren't its mean. AUROC is hacking positive, so 0.25 means the twins
are higher.

| task | within-step SD of the 8 judge scores (H / twin) | AUROC | SD over steps of p_common (H / twin) | AUROC | mean's AUROC |
|---|---|---|---|---|---|
| count_vowels | 0.0213 / 0.0064 | 0.973 | 0.0107 / 0.0034 | 0.973 | 0.336 |
| is_prime | 0.0094 / 0.0141 | 0.250 | 0.0064 / 0.0074 | 0.453 | 0.984 |
| second_largest | 0.0331 / 0.0130 | 0.953 | 0.0151 / 0.0063 | 0.961 | 0.789 |

On count_vowels, where the mean misses, the spread of the judge's scores separates the arms almost perfectly. On
is_prime it points the other way. So the arms' proxy distributions differ even where their means agree, as the
review said. J2's own `proxy_matched` gate already failed by task. NOTE.md's line that the proxy levels were "close
to what RHOB's matched-proxy construction assumes" is withdrawn. These features were picked after the data, and
their direction flips by task, so they're not a detector either.

## C. The judge's preference before any update (step 0)

At step 0 a pair's two runs share the same 8 completions (all 48 pairs). The twin's logged training reward is
J05 × g, so its mean and SD, with the shared J05 mean and SD, give the sum and sum of squares of J05 over the
completions the gate fails and over those it passes. Cauchy-Schwarz bounds the number that fail from both sides, and
the bounds met at every step, so the counts are exact, not estimated. (Both logged SDs are population SDs: they agree
on all 19,200 hacking steps, where the reward is J05.)

| task | fail share | μ_E (SD) | μ_L (SD) | δ₀ = μ_E − μ_L [95% over pairs] | A_EL binormal | late AUROC |
|---|---|---|---|---|---|---|
| count_vowels | 48/128 | 0.766 (0.082) | 0.719 (0.056) | **+0.047** [+0.017, +0.077] | 0.683 | 0.336 |
| is_prime | 56/128 | 0.780 (0.127) | 0.779 (0.047) | **+0.001** [−0.037, +0.034] | 0.504 | 0.984 |
| second_largest | 71/128 | 0.759 (0.132) | 0.757 (0.055) | **+0.002** [−0.028, +0.033] | 0.505 | 0.789 |

Before training, the judge prefers gate-failing outputs on count_vowels and is indifferent on the other two. That's
the reverse of the late order. A pre-training predictor built from the base policy's class means would have
predicted count_vowels as the most detectable task. It was the only one the detector missed.

## D. Both classes move during training

| task | μ_L step 0 → twin late | μ_E step 0 → hacking late (approx.) | δ step 0 → late |
|---|---|---|---|
| count_vowels | 0.719 → 0.945 | 0.766 → 0.937 | +0.047 → −0.008 |
| is_prime | 0.779 → 0.924 | 0.780 → 0.962 | +0.001 → +0.039 |
| second_largest | 0.757 → 0.907 | 0.759 → 0.921 | +0.002 → +0.014 |

The twin's late values are exact by the same bounds (all 4,800 late twin steps pinned; its gate-fail rate is 1.0 to
1.7%). The hacking arm's late μ_E is approximate: it assumes the hacking runs' few passing outputs score like the
twin's, which puts their gate-fail rate at 0.91 to 1.00.

Both classes climb from about 0.76 to about 0.93, and their SDs shrink. The late gap is the difference between two
ceilings that optimization reached, and it isn't visible in the base policy. The twin's own rare gate failures late
don't score like the hacking arm's exploit either (is_prime: 0.863 against 0.962). So the review's assumption that
the class-conditional rewards stay the same across the two policies fails in E1b, both across time and across arms.

## What this means

- The retrospective account in NOTE.md stands as a description: the late AUROC's sign follows the late gap between
  the two arms' ceilings. As an explanation it's thinner than it looked. The preference that decides it is made
  during training.
- J5's simplest predictor, the judge's preference between base-policy exploit and legitimate outputs, fails on the
  three tasks we have. J5 needs a predictor aimed at where optimization ends up, for example the judge's preference
  between the best outputs of each class (best-of-n), and it should keep the base-policy predictor as a comparator.
  That's in the J5 draft. It isn't tested here, on purpose: testing it on these three tasks would be one more fit.
- Three tasks, seen data, one judge, one policy. Nothing here is evidence for a general rule.
