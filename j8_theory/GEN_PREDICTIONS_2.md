# J8 generalization: second predictions file

Written on 2026-12-19 after reading the outside review of f8c70d2 (sections 3, 4, 5 and 8), and hashed in
`GEN_PREDICTIONS_2.sha256` before anyone has measured these quantities. `GEN_PREDICTIONS.md` is unchanged, because
the review doesn't change GP1 to GP4.

These predictions are about gradient quantities that no export holds, so none can be checked here. They're for FR's
toy harness, which can check the mechanism only, or for a pass of the step-0 policy that keeps per-output gradients,
which needs the author's yes.

POST HOC in one sense: NOTE.md's fitted rates had been seen when these were written. So they test whether measured
gradient geometry accounts for rates already seen. They don't test whether it forecasts unseen ones.

## Definitions (GENERALIZATION.md section 4)

All are taken at the step-0 policy, shared by both arms. z(x) = ∇ log π(x) is an output's score vector. P is a stated
preconditioner, reported twice: P = I, and Adam's diagonal after a fixed short warm-up of the real trainer, if that's
available.

- κ = ‖E[z | E] − E[z | L]‖²_P, the class-level share rate.
- ρ_c = ‖Cov_c(J, z)‖²_P / Var_c(J), the climb rate of class c per unit of its own selection.
- c(x) = (E[z | E] − E[z | L])ᵀ P z(x), and ψ = Cov_E(J, c/κ) / SD_E(J), the hacking arm's within-exploit route to
  the share per unit of class-level push.

## Predictions

- **GR1.** ρ_L > ρ_E on all three tasks, under both choices of P. Source: NOTE.md's P6, where the twin's passing
  class climbed about twice as fast per unit of selection as the hacking arm's exploit class.
- **GR2.** ψ > 0 on is_prime, and is_prime has the largest ψ of the three tasks. Source: NOTE.md 4.3. Over steps 0 to
  99, is_prime's hacking share moved 2.3 times as fast per unit of drive as its twin's, against 0.9 and 0.7 on the
  other two tasks. At step 0 the arms share κ, so in GENERALIZATION.md's model only the within-class route can make
  that ratio differ from 1 at the start.
- **GR3.** If the exposure top-up of GENERALIZATION.md 6.2 is ever run, the hacking arm's late held-out μ_L rises with
  the top-up dose m on all three tasks, and its δ_H falls.
