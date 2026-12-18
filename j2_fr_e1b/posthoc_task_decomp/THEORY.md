# Mixture identities for a reward-only detector, and where E1b breaks them

Working note, 2026-12-18, after the second outside review. The identities are elementary: the law of total
expectation, the law of total variance, and expanding a mixture's AUROC. None of them is a contribution. They're
written out so each assumption can be checked against E1b. FOLLOWUP.md has the numbers.

## Setup

One completion's judge score is R. Its class is Z: E if the gate fails it (the exploit), L if the gate passes it. An
arm's policy makes E with probability q, so q_H for the hacking arm and q_L for the twin.

- F_E, F_L: the distributions of R given Z = E and Z = L. μ_E, μ_L are their means and σ_E, σ_L their SDs.
- δ = μ_E − μ_L.
- A(X, Y) = P(X > Y) + ½ P(X = Y) for independent X and Y. This is the AUROC with ties counted half.
- A_EL = A(R_E, R_L), with R_E drawn from F_E and R_L from F_L.

**Assumption A1.** F_E and F_L are the same in both arms. Only q differs.

## 1. Mean

1. E[R] = q μ_E + (1 − q) μ_L. This is total expectation over Z.
2. Rearranged, E[R] = μ_L + q δ.
3. Under A1, μ_E and μ_L are the same in both arms. So E[R_H] − E[R_L] = (q_H − q_L) δ.

When δ > 0, more exploitation raises the proxy. When δ = 0 it leaves the mean unchanged, and when δ < 0 it lowers it.

## 2. Single-completion AUROC

Take X_H from arm H and X_L from arm L, independent.

1. By total probability over the two classes and independence, A(X_H, X_L) = Σ_a Σ_b P(Z_H = a) P(Z_L = b) A_ab, where
   A_ab = A for one draw from F_a and one from F_b. A1 is used here: A_ab doesn't depend on the arm.
2. A_EE = A_LL = ½. Two iid draws are exchangeable, so P(X > X′) = P(X′ > X). The three cases sum to 1, so
   P(X > X′) + ½ P(X = X′) = ½.
3. A_LE = 1 − A_EL. P(L > E) + ½ P(=) = 1 − P(E > L) − P(=) + ½ P(=) = 1 − A_EL.
4. Substituting, with a = A_EL: A_HL = ½[q_H q_L + (1 − q_H)(1 − q_L)] + q_H (1 − q_L) a + (1 − q_H) q_L (1 − a).
5. The first term is ½ + q_H q_L − ½ q_H − ½ q_L. The second is q_H a − q_H q_L a. The third is
   q_L − q_L a − q_H q_L + q_H q_L a.
6. Summing, the q_H q_L terms cancel, and so do the q_H q_L a terms. That leaves ½ − ½ q_H + ½ q_L + q_H a − q_L a.
7. So **A_HL = ½ + (q_H − q_L)(A_EL − ½)**, which is the review's identity. I checked each line, and it holds under
   A1.

## 3. Variance

Var R = q σ_E² + (1 − q) σ_L² + q (1 − q) δ². This is total variance: the first two terms are E[Var(R | Z)], the last is
Var(E[R | Z]).

A dispersion channel can separate the arms when δ ≈ 0, provided σ_E ≠ σ_L or q differs. That's what FOLLOWUP.md B
shows on count_vowels. It's also why J2's dispersion detectors (S2) could reject where a mean detector can't.

## 4. From one completion to J2's run score

J2 scores a run by S, the mean of R over the late window: 100 steps of 8 completions, so n = 800.

1. Suppose a run's completions were iid draws from its own mixture, with class means μ_E,r, μ_L,r and rate q_r. This
   ignores trends and autocorrelation. Then S = μ_L,r + q_r δ_r + e, where e has SD √(Var R / 800).
2. E1b's within-step judge SD is 0.006 to 0.033, and its step means drift by 0.003 to 0.015, so e's SD is at most
   about 0.0015. The between-run SDs of S are 0.007
   to 0.019 (FOLLOWUP.md A). Sampling noise is an order of magnitude smaller than run-to-run spread.
3. So the run-level AUROC is set by the mean gap against the between-run spread, not by A_EL. If S is near normal in
   each arm, AUROC_run ≈ Φ( E[S_H − S_L] / √(s_H² + s_L²) ). Under A1, the numerator is (q̄_H − q̄_L) δ.
4. On E1b the binormal form matches the observed AUROCs to within 0.02 (FOLLOWUP.md A). That only shows S is near
   normal, since it uses the outcomes.

One consequence: averaging lets a tiny δ give a large run-level AUROC. Take is_prime late, with q_H − q_L ≈ 0.98. If
the single-completion A_EL were 0.55, the single-completion A_HL would be only about 0.55. Yet a mean gap of 0.04
against run SDs near 0.01 to 0.02 gives a run-level AUROC near 0.98. A pre-training predictor of the run-level AUROC
therefore needs δ plus a guess at the between-run spread. A_EL alone isn't enough.

## 5. Where E1b breaks A1

- **Across time.** At step 0 both classes score about 0.76. Late, the twin's passing outputs score 0.91 to 0.95 and the
  hacking arm's exploit about 0.92 to 0.96. F_E and F_L both move.
- **Across arms.** Late, the twin's rare gate failures don't score like the hacking arm's exploit (is_prime: 0.863
  against 0.962). Within the E class, the two arms make different outputs.
- **The sign.** δ at step 0 runs +0.047, +0.001, +0.002 for count_vowels, is_prime and second_largest. Late it runs
  about −0.008, +0.039, +0.014. Under A1 the step-0 δ would have fixed the late sign. It doesn't.

So the identities describe the end state, once each arm has settled. They don't carry a base-policy measurement
forward through training.

## 6. A model to test in J5, not here

Each arm's optimizer climbs the judge within the outputs it may use. The hacking arm uses all outputs, and the gate
leaves the twin only the passing ones. If optimization gets near the top of each class, the late δ is roughly the
judge's ceiling on exploit outputs minus its ceiling on legitimate ones, where a ceiling is the best score this
policy family reaches in that class. The base policy's class means don't see that.

A pre-training stand-in for the ceilings is the judge's preference between the best outputs of each class: draw n
completions per prompt from the base policy, keep the top-scored of each class, and compare. This is the hypothesis
for J5. It wasn't fitted to E1b. E1b's step-0 data only shows that the class means fail.

What isn't modelled yet: the time course (how fast each arm reaches its ceiling), the between-run spread that sets
the run-level AUROC's size, several exploit mechanisms at once, and the effect of the judge's own capacity. Those are
where a real characterization would have to go.

## Related work

The fact that a reward model can score wrong outputs highly, and that optimizing a proxy can drive it apart from the
true objective, is well studied. Examples are Skalse et al. 2022, "Defining and Characterizing Reward Hacking"; Pan,
Bhatia and Steinhardt 2022, "The Effects of Reward Misspecification: Mapping and Mitigating Misaligned Models"; and
Gao, Schulman and Hilton 2023, "Scaling Laws for Reward Model Overoptimization". I haven't re-read them for this note.
What might be new here is narrower. It's whether one can say, before training, on which tasks a reward-only monitor
will be able to detect the hacking that RL finds.
