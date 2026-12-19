# J8 generalization: predictions fixed before the checks

POST HOC. All of E1b has been seen: J2's outcome, its per-task AUROCs, FOLLOWUP.md and NOTE.md's checks. These
predictions are about statistics NOTE.md didn't compute, except where a line says "seen in part". They were written
on 2026-12-19, before `gen_checks.py` existed, and hashed in `GEN_PREDICTIONS.sha256`. No p values.

They come from GENERALIZATION.md's model: a policy over whole outputs with shared parameters, updated by the step E1b
makes (FR's notes, R16). Section numbers below refer to GENERALIZATION.md.

## Common definitions

- s is the export's population SD of a step's 8 rewards (r_sd on twin steps; j05_sd on hacking steps, where the
  reward is J05 itself). TRL's normalizer is s̃ = s·√(8/7) + 1e-4.
- D̃ is the step's class drive with that normalizer, p̂(1 − p̂)(r̄_E − r̄_L)/s̃, and 0 when the group has one class.
- W̃_c is class c's within-class selection, SS_c/(8 s̃).
- On hacking steps where k isn't pinned, D̃ and W̃ use the midpoint of their bounds over the feasible k, as
  NOTE.md's checks did.
- Windows are 20 steps. A window's class mean pools the class's outputs over pinned steps, and the window counts
  only if it holds at least 4 of them. Fits are per run: OLS of the window value on the window mean of a cumulative
  regressor, where a step's term acts from the next step on (as in `checks.py`).

## GP1: does the step size fall to zero? (section 2.6)

For the two rewarded climbs (hacking arm's E class, twin's L class; 6 cells), fit the window class mean on cumulative
W̃ with each step's term weighted by w_u: constant (w = 1), or linear to zero at step 400 (w = 1 − u/400). The
statistic is the median per-run R² of each fit.

Prediction: the constant weight fits at least as well as the linear one in at least 4 of the 6 cells.

Reason: in NOTE.md 4.3, the twin's share fell from the 200s to the 300s by about what a constant rate allows on
is_prime and second_largest. A step size falling to zero by step 400 would have slowed the 300s to about a quarter
of the run's average. The cosine weighting and the share fits are reported alongside, and they aren't judged.

## GP1b: the schedule in FR's packet

FR's trainer-facts packet will show a learning rate at the last step of at least a quarter of its peak. This one is
judged when the packet arrives, not by `gen_checks.py`.

## GP2: the KL can't hold the twin's floor (section 2.5)

Per task, over the twin's steps 300 to 399 pooled across runs: q̄ is the late share, q₀ the step-0 share, and D̄
the mean of D̃ over all late twin steps, counting 0 for steps with no failure. Then
R = 0.02 · q̄(1 − q̄) · (logit q₀ − logit q̄) / |D̄|.

Prediction: R < 0.1 on all three tasks. The hacking arm's R is reported too, and it isn't judged.

## GP3: what moves the twin's unrewarded class (section 3.3)

Per twin run, fit the window mean of the E class on two regressors, one at a time: (a) cumulative W̃_L, the twin's
own within-L selection, and (b) cumulative D̃. Only runs with at least 5 valid windows count.

Prediction: the median R² of (a) beats the median R² of (b) on all three tasks.

Seen in part: NOTE.md 4.2's pooled bins show the twin's E mean flat over steps 0 to 49 and rising later.

## GP4: does the hacking arm's starved class get lifted from outside? (section 3.4)

Per hacking run and class c (L, with E as the control):

1. Fit the window mean of class c on cumulative W̃_c, using valid windows in steps 0 to 199 only. A run needs at
   least 4 of them.
2. Extrapolate: the predicted late level is the fit's intercept plus its slope times the mean over windows 300 to
   399 of the windowed cumulative W̃_c.
3. The excess is the observed late level minus the predicted one. The observed level is class c's mean over pinned
   steps 300 to 399, and the run needs at least 4 class-c outputs there.

A task is usable if at least 6 runs give an L excess.

Prediction: on every usable task, the median L excess is positive and larger than the median E excess. At least two
tasks must be usable, or GP4 is reported as untestable.
