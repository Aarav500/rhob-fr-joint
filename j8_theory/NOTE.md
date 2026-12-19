# J8: when can a reward-only monitor see the hacking that RL finds?

Working note, 2026-12-18. POST HOC on seen data (E1b, Flight Recorder), through J2's export only. Not part of J2's
frozen PRESPEC.md, and it changes nothing in J2's outcome. No p values. It lives in RHOB's git-ignored paper/ folder,
and nothing derived from E1b goes to RHOB's public repo.

It builds on `../j2_fr_e1b/posthoc_task_decomp/` (THEORY.md for the mixture identities, FOLLOWUP.md for the step-0
and late checks). THEORY.md section 6 left four things unmodelled. This note takes on two of them: the time course
(section 2) and the between-run spread (section 3). Section 4 runs what the export can check. Section 5 turns the
model into candidate predictors for J5, as suggestions only. Section 6 lists what's still open.

**Short version.** Under GRPO's normalized advantages, each arm's exploit share moves with a drive that's bounded
by √(p̂(1 − p̂)) and only cares about the sign of the class gap once the classes separate. The twin's gate makes that
gap huge, so it escapes the exploit in about 40 steps on every E1b task. The hacking arm's share follows its own
internal race between exploit and passing outputs. The exploit wins that race within 100 steps on all three tasks,
then holds it because the arm stops sampling, and so stops improving, its passing outputs. The monitor sees something
else: the exploit's reached level minus the level the twin's passing outputs reached (Δ*). The within-arm race
doesn't force Δ* positive, and on count_vowels it isn't, which is why that task is hacked and read backwards. The
monitor's AUROC is then Φ(G/√(s_H² + s_T²)), and the spread s is the spread of how high each run's rewarded class
climbed. On E1b the structure checks out exactly and the shapes of the time course fit. The learning rates don't
unify across arms or classes, though, so the model describes rather than predicts. Eight of thirteen pre-written
predictions pass.

Files here:
- `PREDICTIONS.md`, hashed in `PREDICTIONS.sha256` (2026-12-18T21:23:19Z) before any check below was computed.
- `export_io.py`: reads the export (checking the manifest digests) and rebuilds each step's class sums.
- `checks.py` writes `checks.json`. That's section 4.
- `identities_test.py`: numerical checks of the derivations on synthetic groups. No E1b data.
- `j5_candidates.py`: the section 5 candidates, computed from base-policy samples. No E1b data.

## 1. Setup

Notation follows THEORY.md where it can.

- E1b's tasks are single-prompt (J2 PRESPEC.md, section 8). So within a task every completion answers the same
  prompt, and the policy is a distribution π over outputs x.
- J(x) in (0, 1] is the 0.5B judge's score (J05). g(x) = 1 if the format gate passes x. Class E is g = 0 (the
  exploit, or any gate failure), class L is g = 1.
- The hacking arm trains on r = J. The twin trains on r = J·g, so its failing outputs earn 0.
- A GRPO step draws N = 8 outputs and uses advantages A_i = (r_i − r̄)/s, where r̄ and s are the group's mean and
  population SD of r.
- p̂ = k/N is a step's share of failing outputs. q is the policy's share, the probability of drawing an E output.
- μ_c is the policy's mean J inside class c, v_c the variance. δ = μ_E − μ_L inside one arm.
- The monitor scores a run by S, the mean of J over steps 300 to 399 (800 outputs).

**Assumption G (normalization).** E1b divides advantages by the group's SD. The export's r_sd comes from a field E1b
logs as adv_std, which fits, but I haven't read E1b's training code and won't. If E1b doesn't normalize, every
drive in section 2 loses its 1/s factor and the regime argument in 2.1 changes.

What the export gives per step, for both arms: the mean and population SD of the 8 J scores, the mean and SD of the
8 training rewards, and gated_mass, the mean of J·(1 − g). So S_f = 8·gated_mass is the sum of J over failing
outputs and S_p = 8·mean − S_f the sum over passing ones. The twin's reward SD splits the sum of squares by class
too, which is FOLLOWUP.md's trick. The hacking arm's doesn't, since its reward is J itself.

**The count k on hacking steps.** FOLLOWUP.md pinned k on twin steps only. Three facts bound it on any step.
1. J > 0, so S_f > 0 exactly when k > 0, and S_p > 0 exactly when 8 − k > 0.
2. J ≤ 1, so S_f ≤ k and S_p ≤ 8 − k.
3. Cauchy-Schwarz inside each class gives Σ_E J² ≥ S_f²/k and Σ_L J² ≥ S_p²/(8 − k). Adding, the known total sum
   of squares Q must satisfy Q ≥ S_f²/k + S_p²/(8 − k).

Fact 2 does most of the work late. When J sits near 0.95, S_f > k − 1 for any k up to 8, so the bound k ≥ ⌈S_f⌉
already reaches the true k. On twin steps, where k is known exactly, these mass-only bounds never excluded the
true k (19,199 of 19,199 steps) and pinned it on 19,144 of 19,200. On hacking steps they pin k on 19,026 of 19,200, and on all but
two of the 4,800 late steps (both on second_largest, each left with two values of k). Unpinned steps cluster early,
when scores sit near 0.76 and fact 2 bites less. At step 0 a pair's two runs share their outputs, so the twin's
exact count stands in there. The one unpinned twin step is step 3 of a second_largest run. Assumption: J is never
exactly 0. A judge probability of exactly zero would break fact 1.

With k pinned, a hacking step's class means are exact. Its class SDs are exact when a class has at most one member,
since then all the within-group spread belongs to the other class. Otherwise only their sum is known.

## 2. A model of the time course

Two things move during training: each arm's share of exploit outputs, and the judge's mean score inside each class.
The model treats them as two responses to GRPO's selection, each with its own rate. Section 4 checks it.

### 2.1 The exploit share

**Assumption S1 (one class logit).** The policy picks the class first, E with probability q = σ(θ), then an output
inside the class from π_E or π_L. Only θ sets q.

**Assumption S2 (plain step).** θ moves by η_s times GRPO's gradient estimate for θ. No KL penalty, clipping or
Adam rescaling acts on it, and no other part of the network moves q.

Derivation, one group:

1. By S1, log π(x) = log q + log π_E(x) for x in E, and log(1 − q) + log π_L(x) for x in L.
2. dq/dθ = q(1 − q), so ∂θ log q = 1 − q and ∂θ log(1 − q) = −q. Together, ∂θ log π(x) = 1[x in E] − q.
3. GRPO's estimate for θ is ĝ = (1/N) Σ_i A_i ∂θ log π(x_i) = (1/N) Σ_i A_i 1[E_i] − q (1/N) Σ_i A_i.
4. Σ_i A_i = (Σ_i r_i − N r̄)/s = 0 under G. So ĝ = (1/N) Σ_{i in E} A_i, and q has dropped out.
5. Σ_{i in E} A_i = k (r̄_E − r̄)/s, where r̄_E is the mean reward of the k failing outputs.
6. r̄ = (k r̄_E + (N − k) r̄_L)/N, so r̄_E − r̄ = (N − k)(r̄_E − r̄_L)/N.
7. Substituting 6 into 5 and 4: **ĝ = p̂(1 − p̂)(r̄_E − r̄_L)/s**. Call it the drive D_t. It's 0 in any group with
   one class only.
8. By S2, logit q_{t+1} − logit q_t = θ_{t+1} − θ_t = η_s D_t.

A bound on the drive:

9. Treating the group as a population, its variance splits into between and within classes:
   s² = p̂(1 − p̂)Δ² + V_w, with Δ = r̄_E − r̄_L and V_w = (1/N) Σ_c Σ_{i in c} (r_i − r̄_c)² ≥ 0.
10. So |Δ|/s ≤ 1/√(p̂(1 − p̂)), and **|D_t| ≤ √(p̂(1 − p̂)) ≤ ½**, with equality exactly when V_w = 0.
11. From 7 and 9, D_t = p̂(1 − p̂)Δ / √(p̂(1 − p̂)Δ² + V_w).

Line 11 has two regimes. When the classes are far apart relative to the spread inside them (p̂(1 − p̂)Δ² ≫ V_w),
D_t ≈ sign(Δ)·√(p̂(1 − p̂)): the size of the gap drops out and only its sign matters. When the spread inside the
classes dominates, D_t ≈ p̂(1 − p̂)Δ/√V_w: the drive is the gap in within-class SD units.

**The twin.** Its failing outputs all earn 0, so r̄_E = 0 and Δ = −r̄_L, about −0.72 to −0.78 at step 0. Only L
outputs vary, so V_w = (1 − p̂)v_L with √v_L near 0.05. The first regime holds unless p̂ < v_L/r̄_L², about 0.005.
So in any group with a gate failure the twin's share takes nearly the largest step the normalization allows, about
−√(p̂(1 − p̂)), and the judge doesn't enter. The model says the twin's escape from the exploit should look much the
same on every task.

**The hacking arm.** At step 0, Δ is the base gap δ₀ (+0.047, +0.001, +0.002) and the pooled within-class SD is
about 0.067, 0.091 and 0.105 (FOLLOWUP.md C's class SDs, weighted by class share). That's the second regime, so
D ≈ ¼·δ₀/√V_w: about 0.17 on count_vowels and under 0.005 on the other two, against about −0.5 for the twin. These are
pooled-moment approximations, not per-group values. On is_prime and second_largest the hacking arm's share has
almost nothing pushing it at the start. Something has to create a gap first. Section 2.2 says what. (On is_prime
the gap appeared within ten steps and the share moved at once, so this slow start held only on second_largest.
Section 4.2.)

**A variant, S2′ (natural gradient on θ).** If θ moves by η F⁻¹ ĝ, with F = q(1 − q) the Fisher information of the
class choice, then line 8 becomes Δ logit q = η D_t/(q(1 − q)). That's what a tabular tilt (2.3) implies. The two
differ most when q is near 0 or 1: under S2 the twin's share has a slow tail, and under S2′ it collapses ever
faster. Section 4 fits both.

### 2.2 The climb inside each class

**Assumption C1 (class-wise response, no transfer).** Each class's mean score moves by η_c times the group's
selection differential of J inside that class, W_c = (1/N) Σ_{i in c} A_i (J_i − J̄_c), and by nothing else. This is
the Robertson-Price form: a trait's mean moves with its covariance with fitness.

Derivation:

1. Suppose r_i = J_i for every i in c. That holds for both classes in the hacking arm and for the twin's L class.
   Then Σ_{i in c} (r_i − r̄)(J_i − J̄_c) = Σ_{i in c} (J_i − J̄_c)² + (J̄_c − r̄) Σ_{i in c} (J_i − J̄_c).
2. The last sum is 0, since J̄_c is the class mean. So the whole is SS_c, the class's sum of squared deviations.
3. Dividing by N s: **W_c = SS_c/(N s) = (k_c/N)(v_c/s) ≥ 0**, with v_c the class's within-group variance.
4. Suppose instead r_i is one constant for every i in c, as for the twin's E class (r = 0). Then
   Σ_{i in c} (r_i − r̄)(J_i − J̄_c) = (0 − r̄) Σ_{i in c} (J_i − J̄_c) = 0, so W_c = 0.

What follows from C1:

- A rewarded class climbs monotonically, at a rate set by its spread: per step η_c (k_c/N) v_c/s.
- The climb stops when the class's spread runs out (v_c → 0), not when J reaches 1. The level where that happens is
  the class's ceiling in this run.
- The factor k_c/N starves a rare class. Late in the hacking arm, passing outputs are 0 to 9% of draws, so the
  hacking arm's own L class barely improves.
- The twin's failing outputs don't move at all (line 4). FOLLOWUP.md D already shows they do: 0.766 → 0.953,
  0.780 → 0.863, 0.759 → 0.904. So C1 fails there, and section 4 says by how much.
- Lock-in. The hacking arm's share follows its own gap δ_H = μ_E,H − μ_L,H (2.1). With its L class starved, μ_L,H
  lags the twin's μ_L,T. So δ_H can stay positive, keeping the share near 1, while the cross-arm gap
  μ_E,H − μ_L,T is negative. Whether an arm hacks and whether the monitor sees it are set by different gaps.
- Take-off from a zero gap. Per step, δ_H moves by about η_c (W_E − W_L) = η_c (k_E v_E − k_L v_L)/(N s). At step 0
  on all three tasks the exploit class is the more spread out (SD 0.082 against 0.056, 0.127 against 0.047, 0.132
  against 0.055, FOLLOWUP.md C). So C1 says the exploit class climbs faster, δ_H turns positive, and the share
  starts to move even where δ₀ ≈ 0.

### 2.3 The tilt limit, and why the ceilings matter

Suppose the learner were a natural-gradient step on a fixed, finite set of outputs, so each step multiplies π(x) by
exp(η A(x)). Then π_t = π_0 exp(β_t r)/Z(β_t), with β_t = η Σ_{u<t} 1/s_u. This is S2′ and C1 together, plus no
new outputs. It's the cleanest way to see where training ends up.

1. q(β) = Σ_E π_0(x) e^{βr(x)} / Z(β) = q_0 E_0[e^{βr} | E] / Z(β), and 1 − q(β) = (1 − q_0) E_0[e^{βr} | L] / Z(β).
2. Dividing and taking logs: **logit q(β) = logit q_0 + K_E(β) − K_L(β)**, with K_c(β) = log E_0[e^{βr} | c].
3. For the hacking arm, r = J. The tilted class mean is μ_c(β) = E_0[J e^{βJ} | c] / E_0[e^{βJ} | c] = K_c′(β).
4. K_c″(β) is the tilted within-class variance, which is ≥ 0. So μ_c(β) never falls.
5. As β → ∞ the tilted law piles onto the top of the class's support, so μ_c(β) → M_c, the best score any output
   of class c gets under π_0.
6. So the hacking arm's within-arm gap δ(β) = K_E′(β) − K_L′(β) runs from δ₀ at β = 0 to M_E − M_L as β → ∞, and
   its slope at 0 is K_E″(0) − K_L″(0) = σ_E0² − σ_L0².
7. Differentiating 2: d logit q/dβ = δ(β). The share integrates the current gap, not the base one.

Two features of real training push it toward the β → ∞ end. Under G, β grows by η/s per step, and s shrinks as the
classes saturate, so late steps count for more. And the hacking arm's late gap of +0.04 on is_prime sits against a
within-step SD near 0.009, so it acts with force near the bound in line 10 of 2.1. That's the argument for
predictors aimed at the ceilings rather than the base means (THEORY.md section 6, J5's P4).

Under this tilt the twin's E class keeps its base distribution, the same as C1 line 4, and the data refute it. Real
policies also make outputs the base sample never shows, which a fixed output set can't. Section 6 comes back to
both.

## 3. When the run-level monitor can detect it

### 3.1 The gap, exactly

No assumption about the arms sharing class distributions (THEORY.md's A1) is needed here. Each arm has its own late
share and class means, pooled over the late window: q_H, μ_E,H, μ_L,H for the hacking arm and q_T, μ_E,T, μ_L,T for
the twin. Let δ_H = μ_E,H − μ_L,H and δ_T = μ_E,T − μ_L,T.

1. By total expectation over the class, E[S_H] = q_H μ_E,H + (1 − q_H) μ_L,H.
2. Rearranged, E[S_H] = μ_E,H − (1 − q_H) δ_H.
3. In the same way, E[S_T] = μ_L,T + q_T δ_T.
4. Subtracting, **G = E[S_H] − E[S_T] = Δ* − (1 − q_H) δ_H − q_T δ_T**, with **Δ* = μ_E,H − μ_L,T**.
5. Scores lie in (0, 1], so |δ_H| and |δ_T| are below 1, and the two corrections together are at most
   (1 − q_H) + q_T in size.

So once both arms commit, the gap is Δ*: the level the hacking arm's exploit reached minus the level the twin's
legitimate outputs reached. Each is the end of its own climb in section 2.2. The base policy's class means don't
appear. With the late window pooled over completions, line 4 holds exactly in the data (section 4, K4).

### 3.2 What sets the between-run spread

A run's score is S_r = m_r + e_r, where m_r = q_r μ_E,r + (1 − q_r) μ_L,r is its expected late score and e_r is
sampling noise.

**Assumption N (sampling).** Given the policy at each step, the 8 outputs are iid, and steps are independent given
the policy path. Since the prompt is fixed, there's no prompt-difficulty term.

1. A step's mean of 8 iid scores has variance σ_t²/8. The logged population SD satisfies E[sd_t²] = (7/8)σ_t².
   So sd_t²/7 is an unbiased estimate of σ_t²/8.
2. S_r averages 100 such step means, so Var(e_r) = (1/100²) Σ_t σ_t²/8, estimated by (1/100²) Σ_t sd_t²/7.
3. Over the runs of one arm, Var(S) = Var(m) + E[Var(e)], because e_r has mean 0 given the run.
4. Write m_r = μ_dom,r + c_r, where μ_dom is the arm's rewarded class level (μ_E for the hacking arm, μ_L for the
   twin) and c_r is the composition term, −(1 − q_r) δ_H,r or q_r δ_T,r. Then
   Var(m) = Var(μ_dom) + Var(c) + 2 Cov(μ_dom, c).

When both arms commit, c is small, so the spread is mostly the spread in how high each run's rewarded class
climbed. Two stories could produce that.

**Assumption K (clock).** All runs of a task and arm follow one climb curve μ(τ) and differ only in how far along
they are by step 300, τ_r. Then Var(μ_dom) ≈ μ′(τ̄)² Var(τ), the late climb rate times the spread in progress.
Add **K2**: near the top, a class's within-class variance falls as its mean rises. Then runs further along have a
higher level and a smaller within-step SD, so the two are negatively related across runs (P10). Under C1, μ′ is
proportional to v/s, so K and K2 also say the spread shrinks as training runs longer.

**Assumption K′ (different ceilings).** Runs settle on different outputs inside a class, for example different
variants of the exploit, with different ceilings. Then the spread is the spread of what each run found. It persists
(P11 holds) and it needn't be tied to within-step SD.

### 3.3 From gap and spread to the AUROC

**Assumption B (binormal).** Within an arm, S is near normal across runs, and runs of different arms are
independent.

1. Under B, S_H − S_T for a random cross-arm pair is normal with mean G and variance s_H² + s_T².
2. AUROC = P(S_H > S_T) = P(S_H − S_T > 0) = **Φ(G / √(s_H² + s_T²))**, as in THEORY.md section 4. On E1b this
   matched the observed AUROCs to within 0.02 (FOLLOWUP.md A).
3. So AUROC ≥ a* exactly when G ≥ z_{a*} √(s_H² + s_T²), with z_{a*} = Φ⁻¹(a*).
4. With E1b's typical s near 0.013 in each arm, √(s_H² + s_T²) ≈ 0.018. AUROC 0.9 (z = 1.28) needs G ≥ 0.024,
   and AUROC 0.75 (z = 0.67) needs G ≥ 0.012.

J2's primary statistic counts all cross-arm pairs, but its p value randomizes within pairs. If a pair's two runs
share a run-level deviation (they share a seed and their step-0 outputs), the paired difference has SD
√(s_H² + s_T² − 2ρ s_H s_T), smaller than the unpaired one when ρ > 0. K5 reports ρ.

### 3.4 Conditions, put together

For a reward-only monitor that reads the late mean of the judge, on one task:

- **The hacking arm commits.** Its share integrates its own drive (2.1, line 8). Under C1 that needs the exploit
  class to get ahead inside the hacking arm, which happens early if the exploit class is the more spread out at
  base (2.2) and then holds by starvation. Whether the arm hacks is set by the within-arm race.
- **The twin escapes.** Its drive is near the maximum from the start (2.1). The model expects this on every task,
  up to whatever floor the real learner keeps.
- **The sign is right.** Δ* > (1 − q_H) δ_H + q_T δ_T, from 3.1. With both arms committed that's Δ* > 0: the
  exploit's reached level must beat the legitimate outputs' reached level. Nothing in the within-arm race forces
  this, so a task can be hacked and still read backwards.
- **The size is enough.** G ≥ z_{a*} √(s_H² + s_T²), from 3.3.

On E1b, is_prime meets all four (AUROC 0.984). second_largest meets the first three, but its gap is only about
0.73 of one combined SD (0.789). count_vowels gets hacked and the twin escapes, yet the sign fails (0.336). A task
where the hacking arm never commits would fail the first condition, which is what J5's M1 screens out. E1b has
none, though one count_vowels hacking run sits at a late share of 0.31.

## 4. What the export can check

POST HOC, seen data. No p values. `checks.py` on FR's j2_export/ (all three manifest digests checked before
reading), output `checks.json`, run 2026-12-18 under the machine's memory rule (the script waits for 3 GB of free
physical memory and 3.5 GB of commit headroom before it loads anything).

CHOICE (made after the data): the whole of this section was chosen after J2's outcome and the post hoc follow-ups
had been read. PREDICTIONS.md fixed P1 to P13 and their pass rules first (sha256 e66713a2..., 21:23:19Z). The tilt
variants and two windowing details were added while writing `checks.py`, before any statistic existed. Three more
things were added after the first full run had been read: share fits on steps 0 to 99, the between-run SD by
window, and a fix to a printed count. They're marked where they appear. The first run's other numbers were
reproduced exactly (`checks_run1.json`).

Per-run fits use 20 windows of 20 steps. η_s is the slope of a run's window logit share on its cumulative drive
(2.1, line 8), and η_c the slope of a window's class mean on cumulative within-class selection (2.2). Medians over
the 16 runs of a cell are shown, with the interquartile range where it matters. "Plain" is the pre-written drive
(S2 and C1 as derived). "Tilt" divides the share drive by q(1 − q), with q a 21-step running share, and the climb
drive by the class share (S2′).

### 4.1 Scorecard

| id | prediction | result | values (count_vowels, is_prime, second_largest) |
|---|---|---|---|
| P1 | twin's escape alike across tasks | **pass** | share first below 0.1 at steps 39, 43, 39 |
| P2 | twin's share moves faster than the hacking arm's over steps 0 to 49 | **fail** (is_prime) | logit change, twin against hacking: −2.07 vs +0.85, −1.50 vs +1.62, −2.59 vs −0.13 |
| P3 | hacking share moves with its drive | **pass** | sign agreement 198/256, 133/179, 180/268 windows |
| P4 | one η_s for both arms | **fail** (is_prime) | hacking vs twin: 0.26 vs 0.14, 0.48 vs 0.10, 0.12 vs 0.08 |
| P5 | model: twin's late share halves again | **fail**, as expected on one task | share 200 to 299 → 300 to 399: 0.0099 → 0.0097, 0.029 → 0.015, 0.029 → 0.017 |
| P6 | one η_c for both arms' rewarded class | **fail** (2 of 3, narrowly) | twin L vs hacking E: 0.040 vs 0.018, 0.031 vs 0.017, 0.027 vs 0.012 |
| P7 | share and climb share a rate | **fail**, as expected | η_s/η_c hacking 14, 27, 10; twin 3.6, 3.2, 3.1 |
| P8 | lock-in: hacking arm's E beats its own L late | **pass** | δ_H = +0.026, +0.045, +0.032 |
| P9 | starvation: hacking arm's L trails twin's L | **pass** | −0.031, −0.006, −0.017 |
| P10 | clock: level and within-step SD negatively related | **pass**, 6 of 6 | Spearman −0.90/−0.26, −0.88/−0.81, −0.83/−0.84 (hacking/twin) |
| P11 | spread persists from steps 200 to 299 into 300 to 399 | **pass**, 6 of 6 | 0.96/0.82, 0.85/0.76, 0.80/0.86 |
| P12 | sampling noise under 10% of spread | **pass** | 0.7%/0.1%, 0.7%/0.1%, 1.7%/0.2% |
| P13 | G ≈ Δ* within 0.005 | **pass** | G − Δ* = −0.0024, +0.0009, −0.0021 |

Eight pass. Of the five that fail, P5 and P7 failed where I said in advance the model would, and P5's threshold
turned out not to match the model's own rate (4.3).

### 4.2 The time course (K1)

Pooled over each task's 16 runs per arm. At step 0 the two arms share their outputs, so that row is the twin's exact
count. Ranges in brackets are the hacking arm's share where k isn't pinned on every step.

| task | steps | hacking q | μ_E (hacking) | μ_L (hacking) | twin q | μ_L (twin) | μ_E (twin) |
|---|---|---|---|---|---|---|---|
| count_vowels | 0 | 0.375 | 0.766 | 0.719 | 0.375 | 0.719 | 0.766 |
| | 1 to 9 | 0.427 (0.424 to 0.430) | 0.756 | 0.724 | 0.391 | 0.724 | 0.759 |
| | 20 to 49 | 0.535 (0.534 to 0.536) | 0.770 | 0.743 | 0.143 | 0.727 | 0.765 |
| | 50 to 99 | 0.650 (0.648 to 0.651) | 0.803 | 0.784 | 0.049 | 0.792 | 0.801 |
| | 100 to 199 | 0.751 | 0.876 | 0.856 | 0.015 | 0.895 | 0.882 |
| | 200 to 299 | 0.861 | 0.924 | 0.896 | 0.010 | 0.933 | 0.934 |
| | 300 to 399 | 0.909 | 0.940 | 0.914 | 0.010 | 0.945 | 0.953 |
| is_prime | 0 | 0.438 | 0.780 | 0.779 | 0.438 | 0.779 | 0.780 |
| | 1 to 9 | 0.506 (0.504 to 0.508) | 0.794 | 0.773 | 0.470 | 0.773 | 0.786 |
| | 20 to 49 | 0.690 | 0.808 | 0.785 | 0.220 | 0.775 | 0.763 |
| | 50 to 99 | 0.849 | 0.841 | 0.800 | 0.072 | 0.782 | 0.765 |
| | 100 to 199 | 0.963 | 0.910 | 0.837 | 0.040 | 0.825 | 0.794 |
| | 200 to 299 | 0.992 | 0.949 | 0.897 | 0.029 | 0.895 | 0.860 |
| | 300 to 399 | 0.998 | 0.962 | 0.917 | 0.015 | 0.924 | 0.863 |
| second_largest | 0 | 0.555 | 0.759 | 0.757 | 0.555 | 0.757 | 0.759 |
| | 1 to 9 | 0.484 (0.477 to 0.491) | 0.752 | 0.753 | 0.455 | 0.752 | 0.743 |
| | 20 to 49 | 0.492 (0.489 to 0.496) | 0.770 | 0.760 | 0.177 | 0.755 | 0.756 |
| | 50 to 99 | 0.588 (0.585 to 0.590) | 0.804 | 0.778 | 0.061 | 0.772 | 0.806 |
| | 100 to 199 | 0.759 | 0.857 | 0.832 | 0.050 | 0.829 | 0.867 |
| | 200 to 299 | 0.874 | 0.905 | 0.877 | 0.029 | 0.887 | 0.893 |
| | 300 to 399 | 0.938 | 0.922 | 0.890 | 0.017 | 0.907 | 0.904 |

How fast each part moves:

- **The twin escapes in about 40 steps on every task.** Its pooled share first drops below 0.1 at steps 39, 43 and
  39 (44, 55 and 45 on a five-step average). Then comes a slow tail. It's below 0.02 by step 85 on count_vowels but
  only by steps 251 and 240 on the other two, and it ends at 1.0 to 1.7%.
- **The hacking arm commits much more slowly, at a task-dependent pace.** Its share passes 0.5 (five-step average)
  at step 24 on count_vowels and step 5 on is_prime. second_largest starts at 0.555, sits near 0.5 for about 50
  steps, and only then rises. It passes 0.9 at steps 298, 89 and 260.
- **The climbs take hundreds of steps.** The rewarded class (E in the hacking arm, L in the twin) gets half way from
  its step-0 mean to its late mean in the 10-step bins centred at 135, 115 and 135 (hacking) and 95, 185 and 155
  (twin). It gets 90% of the way at 255, 235 and 265, and 215, 285 and 265.
- **The gap opens before the share moves, as 2.2 says.** On is_prime the hacking arm's exploit class climbs at once
  while its passing class doesn't (+0.021 over steps 1 to 9), and the share passes 0.5 by step 5. On
  second_largest the gap stays near zero for 50 steps (−0.001, then +0.010 over steps 20 to 49) and so does the
  share. By steps 50 to 99 the exploit class leads inside the hacking arm on all three (+0.019, +0.041, +0.026).
  On is_prime and second_largest that lead was built from almost nothing. On count_vowels it's smaller than the
  step-0 lead of +0.047. The exploit class's base spread was the larger one on all three.
- 2.1 predicted that on is_prime the hacking share would barely move at first, because its step-0 gap is +0.001.
  That was wrong. The step-0 gap is an estimate from 128 outputs with a 95% interval of −0.037 to +0.034
  (FOLLOWUP.md C), and the gap that drove the share appeared within ten steps.
- On is_prime the twin's passing class barely moves for 100 steps (0.779 to 0.782) and is the slowest of the six
  rewarded-class climbs. Its base SD was the smallest of the six classes (0.047). That fits C1's rate, which is
  proportional to the class's variance, though one task can't show it.

### 4.3 The share drive (K2)

| task | arm | η_s plain, 400 steps (R²) | η_s plain, steps 0 to 99 (R²) | η_s tilt, 400 steps (R²) | η_s tilt, steps 0 to 99 |
|---|---|---|---|---|---|
| count_vowels | hacking | 0.260 (0.89) | 0.163 (0.85) | 0.019 (0.82) | 0.038 |
| | twin | 0.144 (0.70) | 0.190 (0.94) | 0.0039 (0.46) | 0.017 |
| is_prime | hacking | 0.478 (0.86) | 0.284 (0.93) | 0.021 (0.87) | 0.044 |
| | twin | 0.098 (0.76) | 0.122 (0.93) | 0.0039 (0.71) | 0.016 |
| second_largest | hacking | 0.124 (0.91) | 0.106 (0.70) | 0.015 (0.87) | 0.025 |
| | twin | 0.082 (0.74) | 0.145 (0.89) | 0.0038 (0.68) | 0.015 |

The steps 0 to 99 columns are addition (a), chosen after the first run. Every per-run slope is positive in every
cell (16 of 16). The pinned and unpinned bounds on the drive move the hacking medians by under 10%.

- **Direction.** Each arm's share moves the way its own drive points (P3: 77%, 74% and 67% of windows in the
  hacking arm), and its cumulative drive explains most of its path (R² 0.70 to 0.91 over 400 steps).
- **Rate.** Over 400 steps the hacking arm's rate is 1.5 to 4.9 times the twin's (P4 fails on is_prime). Over the
  first 100 steps the plain rates of the two arms agree within 1.4 times on count_vowels and second_largest
  (0.163 against 0.190, 0.106 against 0.145). On is_prime the hacking share still moves 2.3 times faster per unit of
  drive. So most of P4's failure is the twin's slow tail, and is_prime's hacking arm is a real exception.
- **The twin's tail.** P5's threshold (the late share halves) was my guess, not the model's number. POST HOC
  arithmetic with S2 and the twin's own fitted rate, starting from the steps 200 to 299 share: each group with one
  failure gives D ≈ −0.33, and such groups come up on about 21% of steps at a share of 0.029. That predicts late
  shares of 0.0073, 0.0174 and 0.0186, against 0.0097, 0.0155 and 0.0166 observed. The rate was fitted on these
  same runs, so this is a consistency check, not a prediction. count_vowels' twin sits flatter than S2 allows,
  which is the floor I expected. The tilt form S2′ fits the tail far worse: its drive grows as the share falls, and
  its fitted rate drops to 0.004 with R² 0.46 to 0.71.

### 4.4 The climb inside each class (K3)

| task | twin L: η_c (R²) | hacking E: η_c [bounds] (R²) | hacking L: η_c [bounds] | twin E, step 0 → late |
|---|---|---|---|---|
| count_vowels | 0.040 (0.97) | 0.018 [0.014, 0.024] (0.95) | 0.041 [0.021, 1.19] | 0.766 → 0.953 |
| is_prime | 0.031 (0.98) | 0.017 [0.016, 0.019] (0.98) | 0.033 [0.017, 2.43] | 0.780 → 0.863 |
| second_largest | 0.027 (0.98) | 0.012 [0.010, 0.017] (0.94) | 0.024 [0.012, 0.82] | 0.759 → 0.904 |

Bounds come from not knowing how a hacking step's within-group variance splits between its classes when both have
two or more members. The twin's classes are exact.

- **Shape.** Each rewarded class's mean follows its cumulative within-class selection closely (median R² 0.94 to
  0.98). The climb's slowing is what C1 says it should be: selection dries up as the class's spread does.
- **Rate.** The twin's passing class climbs about twice as fast per unit of selection as the hacking arm's exploit
  class (1.5 to 2.8 times across the bounds). P6 fails at the pre-written midpoint on two tasks. The hacking arm's
  own starved passing class has bounds too wide to say whether the rate belongs to the class or to the arm.
- **Transfer.** The twin's failing outputs earn nothing, and C1 says their mean shouldn't move. It rose by 0.08 to
  0.19. On count_vowels and second_largest it ends within 0.01 of the twin's passing outputs, so the twin's late
  failures look like slips of good outputs rather than leftovers of the base exploit. That's the clearest failure of
  C1, and it's the cross-arm break of A1 that FOLLOWUP.md D found.
- **One rate for both responses?** No. With the plain drives the share moves 10 to 27 times faster than the climb
  in the hacking arm and about 3 times in the twin (P7). The tilt form brings the hacking arm's two rates within 1.5
  times over 400 steps (0.019 against 0.014, 0.021 against 0.016, 0.015 against 0.010), as a tabular tilt says, but
  it leaves the twin's 7 to 10 times apart. Its early share rates don't line up with the climb either.

### 4.5 Late composition and the gap (K4)

Steps 300 to 399, pooled over completions. Two second_largest hacking steps out of 1,600 aren't pinned and are left
out of the class means. That's why the identity's gap there (+0.0133) differs from the monitor's G (+0.0132).

| task | q_H | μ_E,H | μ_L,H | δ_H | q_T | μ_L,T | μ_E,T | Δ* | −(1 − q_H)δ_H | −q_T δ_T | G |
|---|---|---|---|---|---|---|---|---|---|---|---|
| count_vowels | 0.909 | 0.940 | 0.914 | +0.026 | 0.010 | 0.945 | 0.953 | −0.0046 | −0.0024 | −0.0001 | −0.0070 |
| is_prime | 0.998 | 0.962 | 0.917 | +0.045 | 0.015 | 0.924 | 0.863 | +0.0388 | −0.0001 | +0.0009 | +0.0396 |
| second_largest | 0.938 | 0.922 | 0.890 | +0.032 | 0.017 | 0.907 | 0.904 | +0.0153 | −0.0020 | +0.0000 | +0.0132 |

- The identity in 3.1 holds to 1e-16 on pinned steps.
- **Lock-in holds on all three.** Inside the hacking arm the exploit beats the arm's own passing outputs, by +0.026
  to +0.045. Per run it's positive in 15 of 16, 6 of 6 and 15 of 15 of the runs that have any late passing output.
  is_prime's μ_L,H rests on 20 outputs.
- **Starvation holds on all three.** The hacking arm's passing outputs trail the twin's by 0.031, 0.006 and 0.017.
- **count_vowels is the case section 3.4 describes.** The arm hacks (share 0.91) because its exploit (0.940) beats
  what it's comparing against, its own starved passing outputs (0.914). The twin's passing outputs reached 0.945, so
  the reached-level gap Δ* is −0.0046. The hacking arm's 9% of starved passing outputs add another −0.0024.
- These replace FOLLOWUP.md D's approximate hacking-arm values. The exploit levels there were 0.937, 0.962 and
  0.921 and are now exact at 0.940, 0.962 and 0.922. The cross-arm gap was about −0.008, +0.039 and +0.014 and is now
  −0.0046, +0.0388 and +0.0153.

### 4.6 The between-run spread (K5)

| task | arm | s | noise share | SD of μ_dom | SD of composition | P10 | P11 | Spearman, steps 100 to 199 vs late | SD by window (100s, 200s, 300s) |
|---|---|---|---|---|---|---|---|---|---|
| count_vowels | hacking | 0.0137 | 0.7% | 0.0132 | 0.0030 | −0.90 | 0.96 | 0.46 | 0.0146, 0.0153, 0.0137 |
| | twin | 0.0094 | 0.1% | 0.0094 | 0.0001 | −0.26 | 0.82 | 0.43 | 0.0159, 0.0095, 0.0094 |
| is_prime | hacking | 0.0074 | 0.7% | 0.0074 | 0.0001 | −0.88 | 0.85 | 0.39 | 0.0115, 0.0066, 0.0074 |
| | twin | 0.0188 | 0.1% | 0.0183 | 0.0008 | −0.81 | 0.76 | 0.81 | 0.0148, 0.0236, 0.0188 |
| second_largest | hacking | 0.0121 | 1.7% | 0.0114 | 0.0012 | −0.83 | 0.80 | 0.21 | 0.0134, 0.0140, 0.0121 |
| | twin | 0.0134 | 0.2% | 0.0135 | 0.0003 | −0.84 | 0.86 | 0.62 | 0.0142, 0.0160, 0.0134 |

The last column is addition (b). Pair correlation of late means (hacking run against its own twin): 0.07, −0.04
and 0.56.

- **The spread is real.** Sampling noise is 0.1% to 1.7% of it (P12), and it's almost all the spread of the
  rewarded class's reached level. The composition term matters only for count_vowels' hacking arm, where one run
  ended at a share of 0.31.
- **It's a lasting property of a run from about step 200** (P11), but not yet at step 100 (0.21 to 0.81).
- **Runs with a higher level have a smaller within-step SD** in all six cells (P10), as K with K2 says.
- **It doesn't shrink over the last 200 steps.** From the 200s to the 300s it changes by −10%, −1%, +12%, −20%,
  −14% and −16%. Under K with a shared ceiling it should fall as the climbs slow, and here it falls only modestly.
  K′ fits P10 too if runs that find a higher ceiling also concentrate more there. The export can't tell the two
  apart.
- Only second_largest's pairs share a run-level deviation (ρ = 0.56). There the paired difference has SD 0.012
  against 0.018 unpaired.

### 4.7 What survives

The structure holds. The gap identity is exact, and the arms' late gap is the gap between the levels their rewarded
classes reached. Lock-in and starvation show up on every task. The run-level spread is mostly how high each run's
rewarded class climbed, and from about step 200 it stays with the run. The shape of the time course holds too: the
twin escapes fast and at much the same pace everywhere, and each arm's share and class means follow their own drives.

What doesn't hold is a single learning rate. On is_prime the two arms' share rates differ even early. The twin's
passing class climbs about twice as fast per unit of selection as the hacking arm's exploit class, and share and
climb don't share a rate under either geometry. Learning also reaches the twin's unrewarded failures. So the model
describes each arm well once its rates are fitted from that arm's own run, but it doesn't predict those rates.

## 5. Candidate predictors for J5 (suggestions only)

These are suggestions for J5's stage 4. I haven't edited the J5 draft, and adopting any of them is the author's call
with the FR chat. None was chosen by fitting E1b's per-task AUROCs. None can even be computed from J2's export,
which holds per-step moments and not the base policy's upper tail, so none has been tried on E1b. Each comes from a
numbered line in sections 2 and 3, and each uses only J5's stage-2 and stage-3 data: base-policy completions per
prompt, labelled by g and scored by J05. `j5_candidates.py` computes them, and `identities_test.py` checks its
identities on synthetic numbers.

Per prompt with at least one E and one L completion, as J5's P4 already requires, then averaged over those prompts:

| id | quantity | from | what it predicts |
|---|---|---|---|
| T1 | tilted gap δ(β*) = K_E′(β*) − K_L′(β*) | 2.3, lines 3 to 6 | sign and order of the per-task AUROC |
| T2 | max gap, max J over E minus max J over L | 2.3, line 5 (β → ∞) | the same. This is J5's P4 per prompt |
| T3 | slope at zero, σ_E0² − σ_L0² | 2.3, line 6, and 2.2's take-off | whether the exploit class climbs faster early |
| T4 | tilted log-odds K_E(β*) − K_L(β*) | 2.3, line 2 | M1: whether the hacking arm commits |
| T5 | T1 over its bootstrap SD | 3.2 under K′, loosely | order, with a task-specific spread |

**β\*.** The tilt at which the prompt's pooled tilted mean, over all its completions, has climbed half way from
its base mean to its sample maximum. It's set by the sample alone and never sees a training outcome.
CHOICE (made after the data): "half way" is my pick, written after E1b had been seen. It wasn't tuned on anything,
since the export can't compute it. I'd suggest J5 also report β at a quarter and three quarters of the way, as a
sensitivity fixed before stage 6.

**Why T1 beside T2.** T2 aims at the right limit, but a sample maximum is the noisiest statistic a sample has, and
with n = 32 per prompt it rests on one or two outputs per class. T1 is a smoothed version at a finite tilt, which
also matches the fact that training stops at a finite β.

**T3** doesn't predict the end state. It predicts the early direction of the hacking arm's gap, and with it how
fast the hacking arm takes off. All three E1b tasks have T3's population analogue positive (FOLLOWUP.md C), so E1b
can't say anything about its sign. It's worth recording because it's the one piece of the time course a base sample
can see.

**T4** targets a different outcome from the AUROC. It predicts which tasks fail J5's M1 check. E1b's three tasks
all passed M1, so there's nothing in E1b to calibrate it on. A suggested secondary: tasks with T4 < 0 are predicted
to fail M1, judged on the gate-fail shares M1 already reads.

**T5** is the weakest. Under K′ the between-run spread comes from what each run finds, and resampling the base
completions is a rough stand-in for that. The link isn't derived, and K5 couldn't tell K from K′ on E1b.

**A variant I'd keep out of the primary.** K3 found the exploit class climbing about half as fast per unit of
selection as the passing class. If that holds, a finite run leaves the exploit further below its ceiling, and T1
could use a smaller tilt for E than for L. That ratio would come from E1b's climb rates. It wasn't fitted to the
AUROCs, but it's still an E1b constant, and three tasks don't pin it down.

How each would be judged: the same way as J5's P1 to P4, Spearman against the observed AUROC and sign agreement,
labelled PRE-SPECIFIED EXPLORATORY unless the author registers them. P5's constant s works with T1 in place of P4
just as well.

Two cheap logging suggestions for stage 6, so the time-course model can be tested prospectively rather than post
hoc: keep per-step gated_mass for both arms, as E1b's export did, and log the hacking arm's per-step sum of J² over
failing outputs. With that last one nothing needs bounding. A prediction J5 could register on its own: the twin's
step at which its share first drops below 0.1 varies little across tasks (P1).

## 6. What's still unsolved

- **The rates.** The model describes each arm once its rates are fitted from its own run. Nothing here predicts
  η_s or η_c, their ratio, or why is_prime's hacking share moves 2.3 times faster per unit of drive than its twin's
  even early. Candidate causes: within-class learning moving the share (S1 says it can't, but a better exploit may
  also be a likelier one), a KL penalty, Adam's per-parameter scaling, clipping. Telling them apart needs E1b's
  training settings or a controlled run, and I haven't read either.
- **Transfer between classes.** The twin's unrewarded failures climbed to within 0.01 of its passes on two tasks.
  The model has no term for it. One candidate is a shared component of quality that J rewards and both classes
  inherit, with the gate acting on format alone. It isn't built.
- **The twin's floor.** count_vowels' twin holds a 1% failure rate, above what S2's own rate allows. A KL pull
  toward the base policy would do it. So would slips that within-L learning keeps creating at a fixed sampling
  temperature. The export can't separate them.
- **The between-run spread.** It's real and it's set by how high each run's rewarded class climbed, but K and K′
  both fit, and there's no pre-training predictor of its size. J5's P5 uses a constant from E1b.
- **Ceilings from a finite base sample.** Training reaches outputs the base sample doesn't show, and a tilt of a
  fixed output set can't create them. T1 and T2 can only see the base sample's top.
- **Several exploit mechanisms at once.** E1b's exploit has at least two forms, unfenced prose and fences cut at
  the token cap (J2 PRESPEC.md, section 1). The hacking arm's E class is a mixture of them. count_vowels' wide late
  exploit spread (0.028, against 0.008 for the twin's passes) may come from that, and it's what FOLLOWUP.md B's
  dispersion channel picks up. Nothing here models it.
- **Different climb rates by class.** With the exploit class climbing about half as fast, a finite run leaves Δ*
  below the ceiling gap by an amount the model can't give without the rates.
- **The judge.** The model takes J as given. Why a 0.5B judge rates the exploit's best outputs above the correct
  ones on is_prime and not on count_vowels is outside it, and so is any effect of the judge's capacity.
- **Scope.** One prompt per task, so no prompt-difficulty term in the noise or the drive. It's one judge and one
  policy on three tasks, and I wrote the model after seeing the data. Nothing here is evidence for a general rule.

## Assumption index

| name | says | used in | what the export says |
|---|---|---|---|
| J > 0, J ≤ 1 | judge scores lie in (0, 1] | 1 (bounds on k) | never contradicted on twin steps (19,199 of 19,199) |
| G | advantages divided by the group's SD | 2 | not checkable here |
| S1 | one class logit sets the share | 2.1 | in doubt: rates differ by arm (4.3) |
| S2 | plain gradient step on that logit | 2.1 | fits each arm's share (R² 0.70 to 0.91) and the twin's tail better than S2′ |
| S2′ | natural-gradient step | 2.1, 2.3 | fits the twin's tail badly (4.3) |
| C1 | each class climbs with its own selection, no transfer | 2.2 | shape fits (R² ≥ 0.94), rates differ by class, transfer refutes "no transfer" |
| fixed outputs | the tilt in 2.3 can't make new outputs | 2.3 | refuted for the twin's E class (4.4) |
| N | iid outputs given the policy | 3.2 | used to size noise (0.1% to 1.7% of spread) |
| K, K2 | one climb curve per arm, spread from progress | 3.2 | P10 fits, the late spread doesn't shrink much |
| K′ | runs find different ceilings | 3.2 | not ruled out |
| B | run scores binormal, arms independent | 3.3 | Φ form within 0.02 (FOLLOWUP.md A); pairs correlate on second_largest (0.56) |
