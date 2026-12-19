# J8, generalized: a policy with shared parameters and the update E1b makes

POST HOC throughout: seen data (E1b), not part of J2's frozen PRESPEC.md, no p values. NOTE.md is unchanged.

The outside feedback's whole item on J8, as the author pasted it in the FR chat on 2026-12-19: "3. J8: Generalize
the mathematical model beyond its scalar-policy assumptions." Nobody has the source document, so there's no more
context than that.

**My reading.** A scalar-policy assumption is one that lets a single number stand in for the policy, or lets each
class move as if it had its own separate policy. In NOTE.md that's four assumptions, plus one result built on two of
them:

- S1: one class logit sets the exploit share.
- S2: a plain gradient step on that logit, with no KL, clipping or Adam.
- S2′: a natural-gradient step on that logit, with the scalar Fisher q(1 − q).
- C1: each class's mean moves with its own selection and nothing else. That's what separate parameters per class
  give, so it's the within-class half of S1.
- NOTE.md 2.3's tilt, which is S2′ and C1 together on a fixed set of outputs.

G (the advantage's normalizer), N (iid sampling), K, K′ and B (run-level spread and the AUROC's form) don't depend on
how the policy is parametrized, so I leave them as they were. FR's reading named S1 and S2. Mine adds S2′, C1 and the
tilt.

This file replaces them with:

- P (section 2): a policy over whole outputs whose parameters every output shares. It replaces S1, and C1 becomes a
  special case (3.2).
- U and O (section 1): the step E1b's trainer takes, as FR read it from TRL 1.14.2 (FR's notes, R16), with the
  optimizer left general until FR's packet arrives. They replace S2 and S2′, which become special cases (2.3, 2.6).
- Section 5: the end point with the KL, in place of the tilt.

The outside review of f8c70d2 (sections 3, 4, 5 and 8, read as data) asked for more than the one line above.
Section 4 answers its point about the failed rate predictions, 6.1 its "incentive–observability gap", 6.2 its
point that lock-in and starvation are only associations, and section 9 its related work. Section 8 corrects its
count of NOTE.md's predictions.

One new assumption, DT in 2.5, is a scalar reduction of its own. I use it only to size the KL's pull on the share,
and say so there.

**Short version.**

- The share's step is (η/ℓ̄)[κ̂ D̃ + selection inside each class] minus the KL, with κ = ‖∇ logit q‖²_P. That's the
  review's route, ∇ logit q = E[z | E] − E[z | L], split into parts that can be measured. S1 and S2 are the case
  κ = 1 with no within-class terms.
- A class mean moves by its own selection, as in C1, plus a push on its whole class and transfer from the other
  class's selection. C1 is the case with neither.
- The three failed rate predictions (P4, P6, P7) become ratios of gradient quantities: κ by arm, ρ_c by class, and
  κ against ρ_c. Nothing is fitted, and nothing's been measured yet. GR1 and GR2 in GEN_PREDICTIONS_2.md say what
  the measurement should show.
- The gap identity, and with it the review's incentive–observability gap, is exact under any policy. New here:
  G = q_H δ_H − σ_L − q_T δ_T. A reward-only monitor sees the hack only if the arm's incentive, weighted by its
  share, beats the starvation gap σ_L.
- The KL is far too weak to hold the twin's share near 1%. A floor needs the passing class's own selection to push
  the share up.
- With the KL, training aims at a finite tilt of the reference, at b_eff = 1/(β s̃). That gives a sixth J5
  candidate, T6.
- On J2's export, GP2 and GP4 pass and GP1 and GP3 fail (section 8). The KL's pull on the twin's late share is
  about 3.5% of its drive. The hacking arm's starved passing class ends above its own-selection extrapolation on
  both usable tasks, while its exploit class ends below. GP3 fails on a tie. GP1's split, where the share and the
  climb prefer different weightings in each arm, is something a schedule alone can't produce.

## Files

- `GEN_PREDICTIONS.md`: GP1 to GP4 and GP1b, with pass rules, written before any check. Its LF sha256 and UTC time
  are in `GEN_PREDICTIONS.sha256` (a7c15f0a..., 2026-12-19T05:14:05Z).
- `gen_identities_test.py`: synthetic checks of every new identity, G1 to G6. All pass. It's a small shared-feature
  softmax over 9 outputs. It isn't a copy of TRL, and it makes no claim about E1b's dynamics.
- `gen_checks.py`: GP1 to GP4 on J2's export. It reuses NOTE.md's reconstruction in `checks.py` and takes the
  export folder as an argument. Output goes to `gen_checks.json` and `gen_checks_stdout.txt`.
- Memory gate, an operating choice that changes no result. The first attempt used the machine's full rule (3 GB free
  physical, 3.5 GB free virtual) and stopped at it after 30 minutes without loading anything. Its log is
  `gen_checks_attempt1_stdout.txt`. On 2026-12-19 the author approved a 1 GB / 1 GB gate for this check only, since
  it loads only J2's 12 MB export. `wait_for_memory` in `export_io.py` now takes the two thresholds as arguments,
  with the full rule as its defaults. `gen_checks.py` passes 1 GB and 1 GB, and `checks.py` still uses the defaults.
  The check still runs before anything is loaded.
- `GEN_PREDICTIONS_2.md`: GR1 to GR3, written after the outside review and before anyone measured what they're
  about. Hash in `GEN_PREDICTIONS_2.sha256` (4029bf15..., 2026-12-19T05:24:12Z). `GEN_PREDICTIONS.md` is
  unchanged.

## 1. The update E1b makes

From FR's notes, R16, read from the code with line citations into TRL 1.14.2, the version E1b's lock pins. A step is
one group of N = 8 completions of the task's one prompt, sampled at temperature 1 with no top-k or top-p and capped
at 256 new tokens.

- **U1 (advantage).** A_i = (r_i − r̄)/s̃, with s̃ = s_{n−1} + 1e-4, where s_{n−1} is the group's SD with divisor
  n − 1. That's NOTE.md's G with a different normalizer. The export logs the population SD s, so s̃ = s√(8/7) + 1e-4.
- **U2 (loss).** dapo: per-token terms summed over the 8 completions and divided by T_tok, their total number of
  completion tokens.
- **U3 (ratio).** The old log-probs are the current ones, detached, so the ratio ρ = exp(log π − stopgrad log π) is
  1 in value and the clip never binds. Its gradient is ∇ log π.
- **U4 (KL).** β = 0.02, and each token's KL term is k3 times the ratio, ρ·(e^u − u − 1), with u = log π_ref − log π
  at that token.

The per-token loss is −(ρ A_i − β ρ k3). Minus its gradient, line by line:

1. −∇ℒ = (1/T_tok) Σ_i Σ_t [A_i ∇ρ_{i,t} − β ∇(ρ_{i,t} k3_{i,t})].
2. ∇ρ = ρ ∇ log π = ∇ log π, since ρ = 1 (U3).
3. ∇k3 = (e^u − 1)∇u = (1 − e^u)∇ log π, since ∇u = −∇ log π.
4. ∇(ρ k3) = k3 ∇ log π + ∇k3 = (e^u − u − 1 + 1 − e^u)∇ log π = −u ∇ log π = ℓ ∇ log π, with ℓ = log π − log π_ref.
5. So **g = (1/T_tok) Σ_i Σ_t (A_i − β ℓ_{i,t}) ∇ log π(x_{i,t} | h_{i,t})**. FR worked line 4 out the same way by
   hand. G1 checks it numerically.
6. Σ_t ∇ log π(x_{i,t} | h_{i,t}) = ∇ log π(x_i), so the policy-gradient part is (1/T_tok) Σ_i A_i ∇ log π(x_i).
   Every token of an output carries its A_i at the same weight, so long outputs aren't down-weighted inside a group.
   The whole step is scaled by 1/T_tok = 1/(N ℓ̄), with ℓ̄ the group's mean completion length.
7. For one token, E_{x_t ∼ π(·|h)}[ℓ ∇ log π] = ∇_θ KL(π(·|h) ‖ π_ref(·|h)), because Σ_x ∇π(x|h) = 0. So the KL part
   is an unbiased estimate of the gradient of the per-state KL, summed over the states the sample visits, with the
   states held fixed. It isn't the gradient of the whole sequence's KL, which would also count how the policy
   changes which states get visited.

**Assumption O (optimizer, general).** θ_{t+1} = θ_t + η_t P_t m_t, where m_t is a momentum average of the g's, P_t a
positive semi-definite preconditioner and η_t the schedule. Adam is P_t = diag(1/(√v̂_t + ε)). Plain SGD is P = I
with m_t = g_t. The settings wait on FR's packet.

**Assumption R (reference).** π_ref is the step-0 policy, and it doesn't change during training. FR's packet should
confirm it.

## 2. The share

**Assumption P (shared parameters).** π_θ(x) = Π_t softmax(z_θ(h_t))[x_t] for any differentiable z_θ, so every
output's probability depends on all of θ. E and L are fixed sets of outputs (gate fails, gate passes), and
q = Σ_{x∈E} π(x). No parameter belongs to a class.

### 2.1 One lemma for any statistic of the policy

Let f be any differentiable statistic of the policy, a share or a class mean, with gradient φ_f = ∇_θ f. Leave
momentum aside until 2.6.

1. One step moves θ by η P g, so Δf = η φ_fᵀ P g + O(η²).
2. With g from section 1, line 5: Δf = (η/T_tok) Σ_i Σ_t (A_i − β ℓ_{i,t}) a_f(x_{i,t}) + O(η²), where
   a_f(x_t) = φ_fᵀ P ∇ log π(x_t | h_t) for a token, and a_f(x) = φ_fᵀ P ∇ log π(x) for a whole output. a_f(x) is
   how much a unit of advantage on x moves f.
3. Take the policy-gradient part, Σ_i A_i a_f(x_i). Write each a_f(x_i) as its class's mean over the group's members
   of that class (ā_E or ā_L) plus a deviation. That gives ā_E Σ_{i∈E} A_i + ā_L Σ_{i∈L} A_i + Σ_c Σ_{i∈c} A_i
   (a_f(x_i) − ā_c).
4. Σ_i A_i = 0, so Σ_{i∈L} A_i = −Σ_{i∈E} A_i.
5. Σ_{i∈E} A_i = k(r̄_E − r̄)/s̃ = N p̂(1 − p̂)(r̄_E − r̄_L)/s̃ = N D̃. These are NOTE.md 2.1's lines 5 to 7 with s̃ in
   place of s. Call D̃ the class drive.
6. Inside class c, Σ_{i∈c} A_i (a_i − ā_c) = (1/s̃) Σ_{i∈c} (r_i − r̄_c)(a_i − ā_c), since the deviations sum to
   zero inside the class. That's (n_c/s̃) Ĉov_c(r, a_f), with n_c the class's count in the group and Ĉov_c its
   sample covariance (divisor n_c).
7. Putting 3 to 6 into 2, with ℓ̄ = T_tok/N:

   **Δf = (η/ℓ̄) [κ̂_f D̃ + Σ_c (n_c/N) Ĉov_c(r, a_f)/s̃] − (η/T_tok) β Σ_{i,t} ℓ_{i,t} a_f(x_{i,t}) + O(η²)**,

   with κ̂_f = ā_E − ā_L.
8. Given the class counts, a group's class-c outputs are draws from π_c, π restricted to c and renormalized. So
   E[κ̂_f] = E_{π_E} a_f − E_{π_L} a_f = φ_fᵀ P γ, where γ = E_{π_E}[∇ log π] − E_{π_L}[∇ log π].

G3 checks line 7's algebra (with s̃, on 2,000 random groups). G4 checks lines 1 and 2 against an exact small step,
for the share and both class means, with a random diagonal preconditioner. The error falls tenfold for each tenfold
cut in η, as a first-order result should.

In line 7 the first term pushes whole classes, scaled by κ̂_f. The covariances are selection inside each class as f
feels it, and the last term is the KL's pull toward the reference.

### 2.2 The share's step

1. q = Σ_{x∈E} π(x), so ∇q = Σ_{x∈E} π(x) ∇ log π(x) = q E_{π_E}[∇ log π]. In the same way,
   ∇(1 − q) = (1 − q) E_{π_L}[∇ log π].
2. ∇ logit q = ∇q/q − ∇(1 − q)/(1 − q) = γ, the vector in line 8 of 2.1. Since E_π[∇ log π] = 0,
   q E_{π_E}[∇ log π] + (1 − q) E_{π_L}[∇ log π] = 0, so γ also equals E_{π_E}[∇ log π]/(1 − q).
3. Apply the lemma with f = logit q. Then a_f(x) = γᵀ P ∇ log π(x), which I'll write c(x): the output's alignment
   with the share. And E[κ̂] = γᵀ P γ = ‖∇ logit q‖²_P, which I'll write κ. It's never negative.
4. So **Δ logit q = (η/ℓ̄) [κ̂ D̃ + Σ_c (n_c/N) Ĉov_c(r, c)/s̃] − (KL term) + O(η²)**.

This is the route the outside review's section 5 proposes: ∇ logit q = E[z | E] − E[z | L] with z = ∇ log π, and
Δ logit q ≈ ∇ logit qᵀ u_t for the update u_t actually made. Here u_t = η P m_t, with Adam's preconditioning in P and
the KL inside g. What the lemma adds is the split of ∇ logit qᵀ u_t into a push on whole classes, selection inside
each class and the KL, each with a quantity that can be measured.

### 2.3 S1 and S2 as a special case

1. Under S1, logit q is one parameter θ_c, so γ = ∇ logit q = e_θc.
2. Under S2, P = I. So c(x) = ∂ log π(x)/∂θ_c = 1[x∈E] − q, and κ = 1.
3. c is constant inside each class, so both within-class covariances in 2.2 line 4 are zero.
4. With no KL, Δ logit q = (η/ℓ̄) D̃. That's NOTE.md 2.1's line 8, with η_s = η/ℓ̄ and D̃ in place of D. G5 checks
   line 2 on an S1 parametrization.

### 2.4 What replaces NOTE.md's drive

The general step differs from NOTE.md's line 8 in four ways.

- **D̃ in place of D.** D̃ = D·s/(s√(8/7) + 1e-4), about 0.935 D. The bound becomes |D̃| ≤ √(7/8)·√(p̂(1 − p̂)) < 0.468
  (G2). The twin's one-failure group gives about −0.309, not −0.331. Every η_s in NOTE.md scales up by about 1.07.
- **κ̂ in place of 1.** κ = ‖∇ logit q‖²_P is how strongly a push on whole classes moves their odds. It depends on how
  different E and L outputs look to the gradient. That changes as the policy does, so nothing ties one arm's κ to
  the other's, or keeps it fixed over training. Since κ ≥ 0, the class-level push always has D̃'s sign on average,
  which is what NOTE.md's P3 found (the share moved with its drive in 67 to 77% of windows). NOTE.md's fitted η_s
  estimates an average of η κ̂/ℓ̄. P4's failure, where the arms' rates differ, is what a κ that differs by arm gives
  (section 4).
- **A route inside each class.** Selection inside a class moves the share when the class's reward covaries with c
  there. This works even in a group with one class, where D̃ = 0. In the hacking arm, if the better exploits are the
  more E-typical ones, the share keeps rising in groups that are all exploit. In the twin's passing class, if the
  better passes are the more E-like ones, training on them pushes the share back up. The twin's failing outputs
  all earn 0, so their term is exactly zero.
- **1/ℓ̄.** Under a plain step, a group of long outputs moves less. Fences cut at the cap run to 256 tokens. FR's
  notes (R18) report that 8 of 16 hacking runs on second_largest were truncation-driven, against 1 of 16 on
  count_vowels and none on is_prime (REGISTERED EXPLORATORY in FR's records). Adam's normalization may absorb some
  of the length effect, and the export has no lengths.

A seen-data pattern fits the third point. NOTE.md 4.3 fitted η_s over all 400 steps and over steps 0 to 99. The
hacking arm's late steps moved its share more per unit of drive than its early ones (full-run 0.26, 0.48, 0.12
against early 0.16, 0.28, 0.11). The twin's late steps moved it less (0.14, 0.10, 0.08 against 0.19, 0.12, 0.15). A
step size shared by both arms can't do both. Under P, a positive within-E route in the hacking arm does the first,
since late hacking groups are mostly all exploit, with D̃ = 0. A κ that falls in the twin, or a within-L route
opposing the escape, does the second. CHOICE (made after the data): this reading was made after NOTE.md's numbers
were seen. It's not a test.

### 2.5 The KL's pull on the share

**Assumption DT (decision token).** The class is set by one categorical choice at a state every output passes
through, so the class choice's KL is the KL between Bernoulli(q) and Bernoulli(q_ref). The rest of the KL is
orthogonal to γ.

1. Under DT, a sample's KL gradient along the class direction is ℓ_class(x)(1[x∈E] − q), with
   ℓ_class = log(π(class)/π_ref(class)).
2. Its mean over x is q(1 − q)[log(q/q_ref) − log((1 − q)/(1 − q_ref))] = q(1 − q)(logit q − logit q_ref).
3. So the KL adds −(η/ℓ̄) β κ q(1 − q)(logit q − logit q_ref) to the expected Δ logit q, beside (η/ℓ̄) κ E[D̃] from the
   class drive. κ cancels from the ratio R = β q(1 − q)|logit q − logit q_ref| / |E D̃|.
4. For the twin at small q, a group has one failure with probability about 8q, and that gives D̃ ≈ −0.31. So
   E D̃ ≈ −2.5q. The KL pull is about 0.02 q (logit q_ref − logit q). They balance only when logit q sits about 124
   below logit q_ref.

So in this reading the KL can't hold a twin floor anywhere near 1% (GP2 computes R from the data). It's a weak force
on the share. Its larger role is everywhere else. FR's notes (R18) put the late logged KL at about 0.11 nats per
token, the median over E1b's 96 runs of steps 375 to 399.

DT is weakest where the class is decided by length, as with fences cut at the cap. There the class contrast is spread
over many tokens, and one Bernoulli may misstate how the KL meets it. I can't say by how much without the harness.

### 2.6 Momentum, Adam and the schedule

1. **Momentum.** m_t averages past g's with weights that sum to 1 over the long run. So movement summed over a window
   is unchanged, up to a lag of about 1/(1 − β₁) steps. NOTE.md's 20-step window fits survive with that lag. β₁
   waits on the packet.
2. **Adam.** P_t = diag(1/(√v̂_t + ε)). **Assumption A1:** v̂ is set by the gradients of all tokens, not by the class
   choice alone, and drifts slowly over a window. Then P is a slowly varying preconditioner, and 2.1 to 2.4 hold
   with it. At the other extreme, a parameter that only the class choice moves would have its v̂ set by the share's
   own drive. Adam would then normalize that drive, and the twin's tail would fall at a pace that doesn't shrink as
   q does, much like S2′. NOTE.md 4.3 found the plain form fits the twin's tail better than S2′. That's what A1
   predicts.
3. **Schedule.** Every cumulative regressor in NOTE.md should carry η_u: Σ_u η_u κ̂_u D̃_u/ℓ̄_u for the share, and the
   same weighting for the climbs. NOTE.md used a constant. If η_u falls to zero by step 400, late steps barely move.
   The share's tail then flattens and the climbs stop. The between-run spread also freezes, which would let K (one
   climb curve, with the spread coming from progress) fit NOTE.md 4.6's spread, which barely shrinks. GP1 asks
   whether the climbs prefer a decaying weight, before the packet says what the schedule is.

### 2.7 The twin's floor

From 2.2 line 4 and 2.5, the twin's expected step at small q is about (η/ℓ̄)[κ E D̃ + Γ_L − KL], where
Γ_L = E[(n_L/N) Ĉov_L(J, c)/s̃] is the pressure from inside the passing class.

1. E D̃ ≈ −2.5q (2.5, line 4).
2. The KL is a few percent of that. GP2 measured about 3.5% late, on every task.
3. So the share levels off only if Γ_L > 0, at q* ≈ Γ_L/(2.5κ). That level is stable: below it the drive is weaker
   than Γ_L and the share rises, and above it the share falls.
4. Γ_L > 0 means the better passing outputs are, to the gradient, the more E-like ones. One candidate fits E1b's
   exploit: longer passes score higher and also come closer to the cap, where a fence can get cut.

A step size that falls to zero would also stop the share, with no floor at all. The two differ in the climbs, which
keep going under a Γ_L floor and stop with the step size. NOTE.md 4.3 found count_vowels' twin flat from the 200s to
the 300s, while is_prime's and second_largest's kept falling at about the constant-rate pace. A schedule shared by
all tasks can't do that alone. In this model, count_vowels' passing class has the larger Γ_L. The export can't
measure Γ_L.

## 3. The climb inside each class

### 3.1 Class means under the lemma

1. μ_c = E_{π_c}[J], and π_c = π/q_c on class c, so ∇ log π_c = ∇ log π − ∇ log q_c = ∇ log π − E_{π_c}[∇ log π]
   (2.2 line 1).
2. ∇μ_c = E_{π_c}[J ∇ log π_c] = E_{π_c}[J (∇ log π − E_{π_c}[∇ log π])] = Cov_{π_c}(J, ∇ log π). Call it γ_c.
3. Apply the lemma with f = μ_c. Then a_{μc}(x) = γ_cᵀ P ∇ log π(x) = Cov_{y∼π_c}(J(y), K(y, x)), where
   K(y, x) = ∇ log π(y)ᵀ P ∇ log π(x). This is the Robertson-Price equation with a kernel: training on x lifts
   class c's mean by how much x's update raises c's good outputs over its poor ones.
4. E[κ̂_{μc}] = γ_cᵀ P γ = Cov_{π_c}(J, c), from the definition of c in 2.2 line 3.
5. So, KL aside:

   **Δμ_c ≈ (η/ℓ̄) [Cov_{π_c}(J, c) D̃ + (n_c/N) Ĉov_c(r, a_{μc})/s̃ + (n_c′/N) Ĉov_c′(r, a_{μc})/s̃]**,

   with c′ the other class. The middle term is the class's own selection, which is all C1 had. The other two are
   new: a class-level push, and **transfer** from selection in the other class.

### 3.2 C1 as a special case

C1 (NOTE.md 2.2) says Δμ_c = η_c W_c, with W_c = (1/N) Σ_{i∈c} A_i (J_i − J̄_c), and nothing else. That's 3.1 line 5
under two restrictions.

1. S1's separate parameters, with a P that doesn't mix the blocks (P = I does). Then ∇ log π(x) for x in c′ touches
   only θ_c and c′'s own parameters. γ_c has no component on either: on θ_c because ∂ log π/∂θ_c is constant inside
   c, and on c′'s parameters because they don't affect c's outputs. So a_{μc} = 0 on c′, and transfer is zero.
2. On S1, c(x) = 1[x∈E] − q is constant inside c, so Cov_{π_c}(J, c) = 0, and there's no class-level push.
3. Inside c, a replicator geometry: tabular logits with P the pseudo-inverse of the class's Fisher matrix, the natural
   gradient that gives NOTE.md 2.3's tilt. Then a_{μc}(x) = J(x) − μ_c, and the own-selection term is
   (1/(N s̃)) Σ_{i∈c} (r_i − r̄_c)(J_i − μ_c). When r = J in class c, that's W̃_c = SS_c/(N s̃), up to a sampling term
   (J̄_c − μ_c) Σ_{i∈c} A_i/N.

Under P, neither restriction holds. So C1 survives only as the own-selection part of 3.1 line 5, and only for a
replicator-like geometry.

### 3.3 The twin's unrewarded class

In the twin, r = 0 on E and r = J on L. So Ĉov_E(r, ·) = 0 exactly, and for c = E, 3.1 line 5 keeps two parts:

**Δμ_E,T ≈ (η/ℓ̄) [Cov_{π_E}(J, c) D̃ + (n_L/N) Ĉov_L(J, a_{μE})/s̃]**.

- **The escape term**, Cov_{π_E}(J, c) D̃. The twin's D̃ is negative. So this term lifts μ_E when the failures that look
  least like failures (lower c) score higher. Punishing failures as a class hits the most typical ones hardest, and
  the ones that look like passes are left. It acts in proportion to the drive, so mostly during the escape.
- **The transfer term**, (n_L/N) Ĉov_L(J, a_{μE})/s̃: the twin's own selection among passes, carried over to its
  failures. It acts for as long as the passing class keeps climbing.

NOTE.md 4.4 found μ_E,T rising by 0.08 to 0.19 and ending within 0.01 of μ_L,T on two tasks. Either term can do that.
To tell them apart with the export, take **Assumption LT (linear transfer):** a_{μE}(x) ≈ τ_E (J(x) − J̄_L) +
noise for passing x. Then the transfer term is about τ_E W̃_L, the twin's own within-L selection. GP3 asks which
regressor tracks μ_E,T better: cumulative W̃_L (transfer) or cumulative D̃ (escape).

### 3.4 The hacking arm's starved class

In the hacking arm, r = J in both classes, and passing outputs are rare late.

1. L's own selection carries the factor n_L/N. That's small late, and NOTE.md calls it starvation.
2. Transfer from E, (n_E/N) Ĉov_E(J, a_{μL})/s̃, is the exploit class's selection carried over. It doesn't starve,
   since most outputs are exploits.
3. The class-level push, Cov_{π_L}(J, c) D̃, also acts, with D̃ ≥ 0 here.
4. So under P the starved class keeps climbing after its own selection dries up, if the outside terms are positive.
   Under C1 it stalls.

GP4 tests this. It fits μ_L,H on the class's own selection over steps 0 to 199, extrapolates to steps 300 to 399,
and asks whether the late level beats the extrapolation, with the arm's E class as a control.

## 4. What sets the three rates (P4, P6, P7)

The review's section 4 points at NOTE.md's three failed rate predictions. P4 asked for one share rate in both arms,
P6 for one climb rate in both arms' rewarded classes, and P7 for one rate shared by share and climb. NOTE.md fitted
each rate per run. Here each fitted rate is η/ℓ̄ times a quantity of the policy's gradients, with no new fitted
constant.

### 4.1 The share rate

1. NOTE.md's η_s is the slope of a run's logit share on its cumulative drive.
2. By 2.2 line 4 and 2.1 line 8, the expected step is (η/ℓ̄)[κ E D̃ + the within-class route], with
   κ = ‖E[z | E] − E[z | L]‖²_P.
3. So η_s ≈ (η/ℓ̄)·κ·(D̃/D), with D̃/D about 0.935, plus whatever part of the route moves with the drive.
4. At step 0 the arms share one policy, so they share γ and the distribution of lengths. Under A1, P starts out much
   the same in both as well. So early on, their share rates can differ mainly through the within-class route. The
   hacking arm has two sources for it, since r = J in both classes. The twin has one, its passing class.

### 4.2 The climb rate

1. NOTE.md's η_c is the slope of a class mean on cumulative W_c, the class's own selection.
2. Split a_{μc} inside class c into its regression on J and a remainder: a_{μc}(x) = ρ_c (J(x) − μ_c) + e(x), with
   Cov_{π_c}(J, e) = 0 and ρ_c = Cov_{π_c}(J, a_{μc}) / Var_{π_c}(J).
3. Cov_{π_c}(J, a_{μc}) = γ_cᵀ P Cov_{π_c}(J, z) = γ_cᵀ P γ_c (3.1 line 2), so
   **ρ_c = ‖Cov_{π_c}(J, z)‖²_P / Var_{π_c}(J)**.
4. For a rewarded class (r = J there), the own-selection term in 3.1 line 5 becomes
   (η/ℓ̄)[ρ_c W̃_c + (n_c/N) Ĉov_c(J, e)/s̃]. The second part is noise around zero, because Cov_{π_c}(J, e) = 0.
5. So η_c ≈ (η/ℓ̄)·ρ_c·(W̃_c/W_c), plus transfer and the class-level push.

ρ_c says how much of class c's reward variation the preconditioned gradient can reach. Under C1's replicator
geometry it's 1 for every class (3.2 line 3), which is why C1 had one climb rate.

### 4.3 What the three failures say

- **P4, the share rate by arm.** η_s,H/η_s,T ≈ (κ_H/κ_T)(ℓ̄_T/ℓ̄_H), plus the difference in routes. κ drifts apart as
  the arms' policies do. Adam's P drifts apart too, since each arm's v̂ comes from its own gradients.
- **P6, the climb rate by class.** η_c of the twin's L over η_c of the hacking arm's E ≈ (ρ_L,T/ρ_E,H)(ℓ̄_H/ℓ̄_T),
  plus transfer. NOTE.md 4.4 measured 2.2, 1.8 and 2.3. In this model either the passing class's reward variation is
  easier for the gradient to reach than the exploit's, or transfer adds to the twin's passing class, or the hacking
  arm's outputs are longer. GR1 (GEN_PREDICTIONS_2.md) predicts the first at step 0. One seen number leans the same
  way (POST HOC): inside the hacking arm, its own passing class climbed at 0.041, 0.033 and 0.024 per unit of own
  selection, close to the twin's passing class and about twice its own exploit. A length or P difference between the
  arms can't do that. The hacking L bounds are wide, though, and transfer also feeds that class (3.4).
- **P7, share against climb.** η_s/η_c ≈ κ/ρ_c. NOTE.md got one rate for both by taking each from its own idealized
  geometry: S1 with P = I gives κ = 1 (2.3), and C1's replicator gives ρ_c = 1 (3.2). Under one real P they're the
  squared norms of two different vectors, γ for the share and Cov_c(J, z) for the climb, and nothing makes them
  equal. In E1b the share's rate ran 3 to 28 times the climb's, from NOTE.md 4.3's η_s (full and early) and 4.4's
  η_c. Ignoring the routes, that's κ/ρ_c: a push on whole classes moved their odds far more than selection moved a
  class mean, per unit of reward signal. My guess at why: whether an output has fences is a big difference to the
  gradient, and a few points of judge score inside a class is a small one. Nobody has measured it.
- **The KL** subtracts from each rate a term that grows as the policy drifts from the reference. It's small on the
  share (2.5), and nobody has sized it on the climbs. FR's per-step KL logs for each arm would.

None of these quantities is in the J2 export. κ, ρ_c and the routes at the step-0 policy need per-output gradients
for a sample of base completions, plus a stated P. J5's stage-2 sample would do. ℓ̄ and the KL need per-step logs.
GEN_PREDICTIONS_2.md (hashed 2026-12-19T05:24:12Z) fixes GR1 and GR2 about them before anyone measures them.

## 5. Where training ends, with a KL

NOTE.md 2.3's tilt, π ∝ π_0 e^{βr}, came from a natural-gradient step on a fixed set of outputs, with no KL.

1. Take a tabular policy and the objective each step climbs, F(π) = E_π[A] − β KL(π ‖ π_ref), with A held as a fixed
   function of the output.
2. Setting F's derivative along the simplex to zero gives log(π/π_ref) = A/β + const, so π* ∝ π_ref exp(A/β). G6
   checks it.
3. A = (r − r̄)/s̃, so in reward units π* ∝ π_ref exp(r/(β s̃)). That's **a tilt of the reference at
   b_eff = 1/(β s̃)**.
4. s̃ is about the reward's SD under the policy itself. So b_eff solves b σ(b) = 1/β = 50, where σ(b) is the
   reward's SD under the tilt at b. Both come from the base sample.

Lines 1 and 3 are approximations. A is standardized within each group of 8, not over the policy, and line 1 treats
the group's mean and SD as fixed while π moves. With function approximation and 400 steps, training may also stop
short of π*.

What survives from NOTE.md 2.3: the end point is still a tilt, and it still aims at the top of each class. What's new
is a finite target, set by β and the reward's own spread. For a finite base sample, b σ(b) rises and then falls back
toward 0. If its peak is below 50, the stationary tilt sits at the top of the sample, and T2 (the max gap) is the
right limit.

**A sixth candidate for J5 (suggestion only, not tested, not fitted to anything).** T6 =
K_E′(b†_H) − K_L′(b†_T), the hacking arm's tilted exploit mean minus the twin's tilted passing mean. Each b† is the
smaller root of b σ_a(b) = 1/β for that arm's reward (J for the hacking arm, J·g for the twin), or +∞ if b σ_a(b)
never reaches 1/β. It's fixed by the trainer's β and the base sample, with no free choice like T1's "half way".
`j5_candidates.py` doesn't compute it yet, and I haven't edited the J5 draft.

## 6. Detectability

NOTE.md section 3 doesn't use S1 or S2.

- The gap identity, G = Δ* − (1 − q_H)δ_H − q_T δ_T, is algebra on class means. It's exact under any policy and any
  update, and it held to about 1e-16 on pinned steps (NOTE.md 4.5).
- The spread decomposition uses N (8 iid outputs given the policy). U's sampling, at temperature 1 from one prompt
  with no top-k or top-p, gives exactly that. The sd²/7 estimator uses the export's population SD, as before.
- The binormal form is assumption B, unchanged.
- K's claim that the spread shrinks as training runs on needs the step size to stay up (2.6, line 3).
- The four conditions in NOTE.md 3.4 stand. The first, that the hacking arm commits, now reads: in the hacking arm,
  κ̂ D̃ plus the within-class terms has to stay positive. A task can now commit with δ_H near zero, if the better
  exploits are the more E-typical ones.

### 6.1 The incentive–observability gap

The review's section 3B suggests the name "incentive–observability gap" for δ_H against Δ*, and suggests it as the
central concept. It survives exactly, and it gets one more line.

1. δ_H = μ_E,H − μ_L,H and Δ* = μ_E,H − μ_L,T. Subtracting gives **Δ* = δ_H − σ_L**, where σ_L = μ_L,T − μ_L,H is
   the starvation gap. NOTE.md's P9 found σ_L > 0 on all three tasks.
2. Put that into NOTE.md 3.1's identity, G = Δ* − (1 − q_H)δ_H − q_T δ_T. The result is
   **G = q_H δ_H − σ_L − q_T δ_T**. The monitor's gap is the hacking arm's incentive weighted by its share, minus the
   starvation gap, minus a small twin term. On count_vowels, with NOTE.md 4.5's rounded values, that's
   0.909 × 0.026 − 0.031 − 0.0001 ≈ −0.0075, against the observed −0.0070. The difference is rounding.
3. Lines 1 and 2 are algebra on class means, so they hold exactly under any policy and any update.
4. So the arm is rewarded for hacking while its exploit scores below the twin's passing outputs (δ_H > 0 and
   Δ* < 0) exactly when 0 < δ_H < σ_L, that is μ_L,H < μ_E,H < μ_L,T. The monitor's run-level gap G is negative
   while the arm hacks when q_H δ_H < σ_L + q_T δ_T.
5. Both arms start from one policy, so each class's step-0 mean is the same in both. Write δ₀ = μ_E,0 − μ_L,0 for
   the base gap, and C_c,a for class c's climb in arm a (its late mean minus its step-0 mean). Then
   δ_H = δ₀ + C_E,H − C_L,H, σ_L = C_L,T − C_L,H and Δ* = δ₀ + C_E,H − C_L,T.
6. So the gap is open when C_L,H − δ₀ < C_E,H < C_L,T − δ₀. The exploit's climb plus its head start has to beat the
   hacking arm's own passing class, and fall short of the twin's.

E1b's values, from NOTE.md 4.2's table (rounded, POST HOC):

| task | δ₀ | C_E,H | C_L,H | C_L,T | δ_H | Δ* |
|---|---|---|---|---|---|---|
| count_vowels | +0.047 | 0.174 | 0.195 | 0.226 | +0.026 | −0.005 |
| is_prime | +0.001 | 0.182 | 0.138 | 0.145 | +0.045 | +0.039 |
| second_largest | +0.002 | 0.163 | 0.133 | 0.150 | +0.032 | +0.015 |

On is_prime and second_largest the exploit climbed more than either arm's passing class, so both gaps are positive.
On count_vowels it climbed the least of the three, and only its head start kept δ_H positive. The twin's passing
class out-climbed it by 0.052, more than the head start. Even the hacking arm's starved passing class out-climbed it
there.

What the general model says about when this happens. By 3.1 and 4.2, a class's climb from its own selection runs at
about (η/ℓ̄)·ρ_c·(n_c/N)·(its within-class variance)/s̃, and transfer and the class-level push add to it. The exploit
in the hacking arm and the passing class in the twin both have close to full exposure late. So the gap opens when
two things hold together:

- The twin's passing class out-climbs the hacking arm's exploit by more than the exploit's head start δ₀. Per unit of
  selection, that comes down to ρ_c times the within-class variance, plus transfer and the push.
- In the hacking arm, the passing class's missing exposure isn't made up by transfer and the push, so it ends below
  the exploit.

Both are about gradient geometry and base variances, so both are measurable at the step-0 policy (section 4). That's
the link to observability: whether a reward-only monitor sees the hack depends on how learnable the legitimate class
is next to the exploit, as well as on how strong the incentive is.

### 6.2 A controlled test of starvation and lock-in (design only, nothing run)

The review's section 3C notes that lock-in and starvation are associations in E1b. The causal claim is that in the
hacking arm, passing outputs improve less because they're sampled less, and that this keeps the exploit ahead.

- **Intervention: an exposure top-up.** At each step the hacking arm trains on its usual 8 draws, as in E1b. It
  also draws m extra completions at the current weights, conditioned on g = 1 by rejection with refill (the
  mechanism FR recommends in R16). The extra rows get advantages computed among themselves,
  A_j = (J_j − J̄_extra)/s̃_extra, so they sum to zero. By 2.1's lines 3 to 5 with every extra row in L, they add
  selection inside L and no class-level push. Each set of rows is divided by its own token count, so the top-up
  doesn't shrink the regular rows' step through the dapo divisor.
- **Doses and controls.** m = 0, 2 and 4 on the same seeds and the same three tasks, with m = 0 as the E1b-like
  baseline. A sham arm draws the m extra rows and gives them advantage 0, so their tokens enter only the KL term.
  That separates exposure from the KL's pull on extra tokens.
- **Measurement.** μ_L,H comes from held-out evaluation draws conditioned on g = 1, for example 32 every 25 steps,
  never trained on. Then the estimate doesn't depend on how many passing outputs training happened to draw. δ_H uses
  evaluation draws of each class. q_H comes from the regular rows. Δ* and G are taken against the twin.
- **Primary estimand (starvation).** The slope of the late held-out μ_L,H on m, paired by seed. If starvation is
  the cause, the slope is positive. If the hacking arm's passing class is slow for some other reason, such as a
  small ρ_L in that arm's policy, the slope is near zero.
- **Secondary (lock-in).** As m raises μ_L,H, δ_H should fall, and the hacking share's late level with it. On
  count_vowels, where δ_H is only +0.026, a large enough m could make δ_H negative, and the model says the share
  should then fall.
- **What it doesn't control.** Under P, extra selection inside L can move the share through the within-L route
  (2.4). That's measured, not assumed away: report q_H by dose.
- **Gates.** These are training runs, so it's a paid stage and needs the author's yes. Sizing waits on a pilot.
  GR3 in GEN_PREDICTIONS_2.md fixes the predicted direction.

## 7. Which J8 results survive

"Exact" means the result holds under P and U with no new assumption. "Approximate" means it holds to first order in
η or under a named assumption. "Fails" means P and U contradict it or replace it.

| J8 result (NOTE.md) | status | why |
|---|---|---|
| mass-only bounds on k (section 1) | exact | reconstruction from the export, no model |
| Σ_{i∈E} A_i = N D (2.1, lines 1 to 7) | exact, with s̃ | U1 replaces s by s̃, and D̃ ≈ 0.935 D |
| \|D\| ≤ √(p̂(1 − p̂)) (2.1, line 10) | exact, tighter | \|D̃\| ≤ √(7/8)·√(p̂(1 − p̂)) |
| the drive's two regimes (2.1, line 11) | exact | algebra on D̃ |
| the share moves by η_s D (2.1, line 8) | approximate | now (η/ℓ̄)(κ̂ D̃ + within-class terms) minus the KL (2.2); it holds when κ is steady and the within-class terms are small |
| the twin's drive is near its bound and judge-free (2.1) | approximate | true of D̃; the within-L route Γ_L depends on the judge |
| the hacking share barely moves at first on is_prime and second_largest (2.1) | fails | already wrong on is_prime; under P a within-E route can move the share with δ near zero |
| S2′ (2.1) | fails, as before | A1 predicts the plain form for the tail (2.6) |
| W_c = SS_c/(N s) (2.2, lines 1 to 4) | exact, with s̃ | algebra |
| each class moves with its own selection only (C1) | fails | 3.1 adds a class-level push and transfer; C1 is a special case (3.2) |
| the twin's failing outputs don't move (2.2, line 4) | fails | 3.3: the escape term and transfer from passes |
| lock-in (2.2) | approximate | still set by the within-arm race, which now includes the within-class route |
| starvation (2.2) | approximate | true of own selection; transfer can offset it (3.4), and GP4's pass fits that |
| take-off from a zero gap (2.2) | approximate | the within-E route is a second way off zero |
| tilt limit and ceilings (2.3) | approximate, changed | with the KL the end point is a finite tilt of the reference (section 5) |
| gap identity (3.1) | exact | algebra on class means |
| spread decomposition and noise (3.2, lines 1 to 4) | exact | N holds under U's sampling |
| K: the spread shrinks with training (3.2) | approximate | only while the step size stays up (2.6) |
| binormal AUROC (3.3) | unchanged | assumption B |
| incentive against observable gap, δ_H against Δ* (3.4, 4.5) | exact | algebra on class means; 6.1 adds G = q_H δ_H − σ_L − q_T δ_T |
| the four conditions (3.4) | exact, first one reworded | section 6 |
| NOTE.md section 4's data | unchanged | they're data; under P, P4, P6 and P7's failures and the twin's E rise are expected rather than anomalies (section 4) |
| J5 candidates T1 to T5 (section 5) | unchanged as suggestions | T6 added (section 5 here) |

## 8. Predictions and checks

**NOTE.md's count.** `PREDICTIONS.md` (e66713a2...) holds 13 predictions, P1 to P13. Eight passed (P1, P3 and P8
to P13) and five failed (P2, P4, P5, P6, P7). The review's text has the same 13, 8 and 5, but its table has only 9
rows: six passes (P1, P3, P8, P9, P11, P13) and three fails (P4, P6, P7). It leaves out two passes, P10 (runs that
score higher late have a lower within-step SD) and P12 (sampling noise is a small part of the between-run spread).
It also leaves out two fails: P2 (the twin's share falls faster than the hacking arm's rises) and P5 (the twin's
late share keeps falling). P5 and P7 were written expecting the model to fail, and both did.

**GP1 to GP4 (`GEN_PREDICTIONS.md`): two pass, two fail.** Run at 05:52 UTC on 2026-12-19 under the 1 GB gate
(Files), against the hashed rules. A first attempt under the full gate had stopped without loading anything. Values
are medians over a cell's runs, with hacking bounds at their midpoint unless I say otherwise. Everything is in
`gen_checks.json`.

| prediction | result | values (count_vowels, is_prime, second_largest) |
|---|---|---|
| GP1: constant weights fit the climbs at least as well as linear-to-zero ones, in 4 or more of 6 cells | fail, 2 of 6 | R², constant against linear: hacking E 0.951/0.983, 0.976/0.987, 0.941/0.983; twin L 0.973/0.991, 0.981/0.952, 0.983/0.961 |
| GP2: R < 0.1 on all three tasks | pass | 0.035, 0.034, 0.036 |
| GP3: the twin's E class tracks cumulative W̃_L better than cumulative D̃, on all three tasks | fail, 2 of 3 | R²: 0.905/0.707, 0.642/0.400, 0.7690/0.7693 |
| GP4: the hacking arm's L excess is positive and above its E excess, on every usable task | pass, 2 usable tasks | L excess +0.018, (2 runs, not usable), +0.020; E excess −0.037, −0.029, −0.052 |
| GP1b: the packet's last-step learning rate is at least a quarter of its peak | waits on FR's packet | |

- **GP1.** The hacking arm's exploit climb fits a decaying weight better on all three tasks. The twin's passing
  climb fits constant weights better on two. The share fits, reported and not judged, lean the other way in each
  arm. The hacking share fits constant weights best on all three (0.889, 0.859, 0.915, against 0.815, 0.831, 0.865
  for linear). The twin's share fits linear a little better on two (0.723 against 0.698, 0.764 against 0.759). A
  schedule multiplies every term of a step by the same η_u, so it can't make one arm's share and climb prefer
  different weightings. CHOICE (made after the data): I read this as per-unit rates changing over training, with the
  share's rate (κ, or the within-E route) rising late in the hacking arm while ρ_E falls, and the reverse in the
  twin. P allows that and a schedule alone doesn't. It's the pattern 2.4 found in NOTE.md's full and early η_s. GP1
  can't separate a schedule from those changes, so it says nothing firm about GP1b.
- **GP2.** The KL's pull on the twin's late share is about 3.5% of the class drive on every task, so the KL can't be
  what holds the floor (2.7). The hacking arm, reported and not judged, gives 0.155, 0.096 and 0.065. Those are
  larger because its late drive is small (mean D̃ +0.030, +0.002, +0.044).
- **GP3.** It fails on second_largest by 0.0003 of R², which is a tie. Elsewhere own-L selection wins clearly. In
  all 48 twin runs, the slope on own-L selection is positive and the slope on the (negative) cumulative drive is
  negative. Both terms of 3.3 point the way the model says. Both regressors also grow steadily over the run, so R²
  separates them only weakly, and GEN_PREDICTIONS.md marked this one "seen in part".
- **GP4.** The sign holds at both ends of the hacking bounds: L excess +0.018 to +0.081 and +0.019 to +0.068, E
  excess −0.013 to −0.105 and −0.022 to −0.158. is_prime's two usable runs point the same way (+0.064 against
  −0.029). The twin's passing class, reported and not judged, lands below its own extrapolation on count_vowels
  (−0.039, no run above) and on it elsewhere (+0.006, −0.001). So the unstarved classes land at or below their own
  extrapolation, and the hacking arm's starved class lands above it. Transfer or the class-level push would do that
  (3.4). It doesn't prove either: the late L means come from few outputs, and only runs that still make passing
  outputs late count.
- **Also reported.** NOTE.md's plain share fits, redone with s̃, come out 1.07 times NOTE.md's in all six cells, as
  2.4 said they would.

**GR1 to GR3 (`GEN_PREDICTIONS_2.md`): can't be checked here.** They're about gradient quantities and an
intervention. GR1 and GR2 need per-output gradients at the step-0 policy (section 4). GR3 needs 6.2's runs.

## 9. Related work, unread

The review's section 8 names three papers that overlap with this file's GRPO dynamics. I haven't read them, and
reading them waits on the author's yes, so they're pointers only:

- "Reinforcement Learning with Verifiable Rewards: GRPO's Loss, Dynamics, and Success Amplification"
- "Why GRPO Needs Normalization"
- "On the Hidden Objective Biases of Group-based Reinforcement Learning"

Nothing here claims novelty for GRPO dynamics. Most of the machinery is standard, from the score-function identity in
2.2 to the Price equation in 3.1, written out for E1b's settings. Any new part would be the link to what a reward-only
monitor can see: 6.1's identity G = q_H δ_H − σ_L − q_T δ_T, and the conditions under which an arm hacks while the
monitor's gap points the wrong way. I can't say that part is new either until the literature has been read.

## 10. What waits on FR

**FR's trainer-facts packet.** FR says it's still being verified, so nothing here uses a value from it. Per FR's
message of 2026-12-19, E1b's own config sets five things: 400 steps, 8 generations, a learning rate of 1e-6,
β = 0.02 and 256 max new tokens. Everything else is a library default, which the packet reads from the TRL 1.14.2
and transformers 5.19.0 sources. It should settle:
- The optimizer's β₁, β₂, ε and weight decay (2.6, lines 1 and 2). Weight decay, if nonzero, is one more pull, toward
  zero weights rather than toward the reference.
- The schedule and any warmup (2.6, line 3). GP1b is judged on it.
- Gradient-norm clipping. If it binds, each step's whole gradient is rescaled by its own norm, which changes every
  cumulative regressor's per-step weights.
- Whether the reference stays the step-0 policy (assumption R).
- Gradient accumulation and steps per generation. U takes one group per step, as FR's R16 says.
- Which of S1, S2, S2′, G, C1, N and K each setting breaks, to set beside section 7.

**FR's toy harness.**
- κ over training, and whether it differs between the arms (2.4).
- The sign of the within-class route in each arm (2.4, 2.7).
- How far DT misstates the KL's pull, especially when length decides the class (2.5).
- A1 against a parameter only the class choice moves (2.6, line 2).
- The size of the 1/ℓ̄ effect and dapo's length weighting (section 1, line 6).

**Logs, which need the author's yes.** Per-step completion length and logged KL for both arms would give ℓ̄ and the KL
term directly. FR's R18 already lists G's n_tokens and kl over steps 300 to 399 among the reads that need the
author's yes.

## 11. Still open

- κ, ρ_c and Γ_L come from the network's gradients. Section 4 says how to measure them at the step-0 policy, and
  nobody has. How they drift during training isn't predicted at all.
- Whether training gets near the stationary tilt of section 5, or stops well short.
- Transfer's sign. The model allows either. Section 3's tests can show which way it went on E1b, and they can't say
  why.
- Every derivation here is first order in η. With Adam's per-parameter scaling, a step isn't small in every
  direction, and the second-order terms are unchecked.
- Everything in NOTE.md section 6 that isn't about S1 or S2 still stands: several exploit mechanisms at once, the
  judge's own behaviour, one prompt per task, three tasks and seen data.

## Assumption index

| name | says | where | status |
|---|---|---|---|
| U1 to U4 | E1b's advantage, loss, ratio and KL | 1 | facts from FR's code reading (R16) |
| O | a general preconditioned step with momentum and a schedule | 1 | settings wait on the packet |
| R | the reference is the fixed step-0 policy | 1 | waits on the packet |
| P | shared parameters, no class parameter | 2 | replaces S1 |
| DT | the class is one categorical choice | 2.5 | used only for the KL's pull |
| A1 | Adam's v̂ is set by all tokens and drifts slowly | 2.6 | consistent with NOTE.md 4.3's tail |
| LT | transfer is linear in the source output's score | 3.3 | used only to choose GP3's regressor |
| S1, S2 | NOTE.md's class logit and plain step | 2.3 | now a special case |
| C1 | own selection only | 3.2 | now a special case |
| G | advantages divided by the group's SD | 1 | holds, with s̃ (U1) |
| N | iid outputs given the policy | 6 | holds under U's sampling |
| K, K′, B | NOTE.md's spread and AUROC assumptions | 6 | unchanged, except K needs the step size to stay up |
