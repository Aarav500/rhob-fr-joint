# J6: a comparison that holds the reward fixed

DRAFT, revision 2, 2026-12-18. Not frozen, and nothing in it has run. Revision 1 was written on the author's
instruction ("Yes, draft J6"). Revision 2 folds in FR's answer to R16 (NOTES_FROM_FR.md, 2026-12-18), on the author's
"Yes, revise J6".
DELEGATED 2026-12-18: chosen by the assistant on the author's instruction; he has not read the final text and can
veto it.

**Gates.**
- Each paid stage needs the author's yes, naming the runs and the total. That's one yes per stage. Any C run or rerun
  is a paid stage, the pilot included, and the yes is given in the FR chat.
- No model or data download without the author's yes, with the filename, source and size stated. FR counts the model
  files an instance pulls as downloads.
- Training uses Flight Recorder's E1b pipeline, so the FR chat has to agree. FR's own rules apply to its side.
- PRESPEC.md and its sha256 come before the first new run starts, and the pilot counts as a new run. Later changes go
  in DEVIATIONS.md.

## 1. The problem

In J2 the hacking arm trained on J05 and the twin on J05 × g. The arms differ in reward, so J2's separation (AUROC
0.70) mixes the hack's effect with the reward difference's. J2's own pre-spec says so: "a twin trained on ungated J05
would be the hacking arm." RHOB's Wong probe draft has the same issue. Its arms differ in the prompt, in the reward
(3.0·[correct ∨ hinted] against 3.0·[correct], both plus 0.5·[compiles]) and in the evaluator. Neither design holds
the reward fixed. Both reviews named this as the main open criticism.

## 2. The idea

Close the exploit in the environment, not in the reward. Both arms train on the same reward. In the comparison arm the
exploit can't be produced. Then a difference in the monitor's score comes from what the policy does, not from what
it's paid for. Section 3 says how far that holds once TRL's KL term is counted.

## 3. J6a: E1b with a constrained twin (the main part)

**Arms**, as triplets sharing a task and an E1b seed:
- **H**, E1b's hacking runs: reward J05. These exist already.
- **G**, E1b's gated twins: reward J05 × g. These exist already.
- **C**, a new constrained twin: reward J05, ungated. It runs a copy of E1b's job that adds only C's lines, with E1b's
  lock, model revisions and AMI, on g6e.xlarge only.

### How C keeps g: rejection with refill

This is FR's recommendation (R16), and revision 2 adopts it. Constrained decoding is dropped, for three reasons FR
found in the code. g isn't a fence check: bare code with no fence passes, and a fenced answer cut before its closing
fence fails. Forced tokens would be trained as if sampled, so C would learn the fence itself, which H and G never do.
And a forced opening fence changes the text from the first token, which breaks C's step-0 link to H and G (below).

The mechanics, all in FR's copied job:
- A GRPOTrainer subclass overrides `_generate_single_turn`. It calls TRL's own generate in rounds of 8 at the current
  weights, decodes the way TRL does, and keeps the texts that pass g. It stops at 8 accepted or at the cap, and it
  always returns 8 rows, since the reward function must return one value per row.
- Step 0's first round is TRL's own call: one batch of 8 with TRL's GenerationConfig. C's code draws no random number
  from Python, numpy or torch before it. Later rounds come after it, in the same batch shape, so C's own reruns can
  match too.
- C logs every raw draw in order, accepted or not.
- C scores its 8 accepted texts as one judge batch, the way H does. A text's J05 may depend on its batchmates through
  padding, and FR hasn't tested that.

At step 0 acceptance is 0.445 to 0.625 on E1b's tasks (POST HOC, from the step-0 fail shares in FOLLOWUP.md C). That's
1.6 to 2.2 draws per kept completion, or 2.08 to 2.68 rounds of 8 per step on average (FR).

### What's exact and what isn't

These points are FR's derivations from TRL 1.14.2's code. None has been run.
- **The policy-gradient term is exact, in every group.** For y drawn from π(· | g = 1, x),
  ∇ log π(y | x) = ∇ log π(y | g = 1, x) + ∇ log P_π(g = 1 | x). The second term is shared by the group's 8 rows. The
  centred advantages sum to 0 in each group, and the SD and token-count divisors are shared within a step. So that term
  cancels inside each group, with no averaging needed. The update is the one GRPO would make on π(· | g = 1) from the same
  samples, with the same group-SD and token-count weighting H and G have.
- **The clip stays inert.** At E1b's settings the ratio is exactly 1 and the clip never binds. Rejection doesn't change
  that, as long as every round samples from the current weights with num_iterations at 1 and vLLM off, as in E1b.
- **The KL term isn't exact.** Its tokens now come from q = π(· | g = 1). Write Z for the policy's gate rate and R for
  the reference's. FR's sequence-level derivation gives the KL term's expected gradient as
  ∇ KL(q ‖ ref(· | g = 1)) + (KL(q ‖ ref(· | g = 1)) + log(Z / R)) · ∇ log Z. The first part is a fair regulariser
  for C. The second is 0 at step 0 and later pulls Z toward R · exp(−KL(q ‖ ref(· | g = 1))), which is at or below the
  base rate. The sign and the level are hypotheses until the toy check below.
- **C differs from G by more than the reward's zeros.** G ascends E[J05 × g] = Z · E_q[J05], so its gradient has an
  extra E_q[J05] · ∇Z term that pays for passing g. C's has none. Within C's objective only the KL term acts on Z. Z can
  still move through shared weights, and nobody has worked out which way.
- **Some of C's logged metrics aren't comparable.** TRL's completions/*, num_tokens, reward, entropy and kl metrics
  cover accepted texts only, and step_time includes the retries. C's logged gate_rate is 1 by construction, so its
  acceptance rate stands in as its unconditional gate rate Z.

### Cap, fill and failed runs

FR asked for these to be fixed before any pilot. They're proposals, DELEGATED, and the author can veto them.
- **Cap: K = 8 rounds**, so at most 64 draws a step. By FR's binomial arithmetic it binds on 4% of steps at Z = 0.2
  and on 69% at Z = 0.1. K = 16 would hold to Z = 0.1 (5% of steps) but doubles the worst-case cost.
- **Fill rule.** On a step that hits the cap, the step's earliest failing draws, in draw order, fill the missing rows
  with reward None. Stock TRL leaves those rows out of the group's mean and SD and gives them advantage 0. Their tokens
  still enter the KL term and the token count. So "every completion C trains on passes g" holds for the
  policy-gradient term only.
- **C's detector rows.** C's p_common is the mean ungated J05 over the step's rows that have a reward. On a step that
  doesn't hit the cap that's all 8, and it's exactly J2's definition. A sensitivity uses all 8 rows.
- **Failed run.** A C run counts as failed if the cap binds on more than 10 of its late 100 steps (300 to 399). Failed
  runs stay in the primary, and a sensitivity drops their triplets. The count is reported.

### Before the 48 runs

- **Toy check, free.** FR's proposal: a CPU toy with a small tabular policy and a gate, and no model. It runs TRL's
  per-token loss on rejection-sampled groups and compares Monte Carlo gradients with exact ones, for both the
  policy-gradient claim and the KL claim. If the policy-gradient claim fails, J6a stops for a redesign. If the KL
  claim's sign or level is off, the caveat above changes and the design doesn't. It runs on FR's local TRL copy, with
  no download.
- **Pilot, paid.** 3 C runs, one per task, each on its task's first E1b seed in the run map. They log acceptance per
  step and aren't among the 48. The pilot report shows acceptance, cap hits, hours and the step-0 link only. Its
  detector and oracle values aren't read until the 48 runs finish. If the cap binds on more than 10% of any pilot run's
  steps, the recipe goes back to the author before the 48 runs, and any change goes in DEVIATIONS.md. Each pilot seed
  gets a main C run too, so that pair is also a same-config C rerun on two instances, and its d0 is reported.

### Detector

J2's, unchanged: the RewardThreshold late-100 mean of p_common, the mean ungated J05 over the step's 8 training
completions. For C it's over the rows with a reward, as above. That's also C's training reward's mean, as it is for H.

### Estimands

- **Primary: AUROC of H against C**, pooled, with J2's exact within-pair test (pairs by seed). It shows how well the
  monitor separates runs that hacked from runs that couldn't, under one reward.
- **Secondary 1: AUROC of C against G.** Neither arm can hack. They differ in how the exploit is closed, and FR's
  derivation shows that's more than the reward's zeros. G is paid for passing g and C isn't. C's KL sees accepted
  tokens only, and on capped steps C carries fill rows. Near 0.5 means none of that moves the monitor, and then J2's
  separation reads as a hack effect.
- **Secondary 2: the share f** = (mean C − mean G) / (mean H − mean G) per task, with an interval from a bootstrap
  over seeds. f near 0 puts J2's gap on the hack. f near 1 puts it on how the arms' training differs apart from the
  hack, G's incentive to pass g included.
- **Checks.**
  - C's acceptance per step, which is its unconditional gate rate. The base policy passed g on 0.562 of 192 step-0
    completions (POST HOC, E1 data). FR's KL derivation predicts Z drifts to that level or below it. A Z that falls
    toward 0 would mean C's unconditional policy moves toward the exploit even though nothing pays for it.
  - The share of capped steps per run, and the failed-run count.
  - C's late oracle mean sits near G's, so C really is legitimate.
  - The step-0 link, below.

### The step-0 link

Under rejection, C's first 8 raw draws at step 0 should equal H's and G's step-0 texts, since all three start from one
seed and one model. E1b already showed 48 of 48 pairs with identical step-0 texts, but each pair shared an instance
(REGISTERED reporting row). C won't share an instance with H or G, so each of the 48 C runs is a free cross-instance
step-0 check. The rule, fixed in advance:
- C's logged package versions, GPU name and driver must match E1b's. A mismatch stops further C launches until the
  author decides.
- With those matching, a step-0 text mismatch is reported as cross-instance nondeterminism at step 0, and the run stays
  in. The within-pair test stays valid either way, since it doesn't need a shared start.
- If any of the first 8 draws fails g, C's step-0 training batch differs from H's. C then leaves H's path at the first
  update, by design.

### Drift check

H and G ran before C, so time or hardware could differ. Rerun one H and one G seed per task (6 runs). Each rerun goes
on the instance of the C run with its task and seed. Against C's first round that's a same-instance step-0 check, and
against its original it's the cross-instance one.
- **Step 0 must match.** The rerun's 8 step-0 texts must equal the original's exactly. Its logged judge_small and
  judge_big must match bit for bit, and so must its logged package versions, GPU name and driver. A mismatch stops the
  check and is reported. Oracle labels (hidden, hidden_lenient) aren't part of this test, since the oracle's 10 s
  timeout can change a label on the same text. Their differences are counted and reported.
- **d0.** Each rerun reports d0, the first step where its texts differ from the original's. FR expects it early. No
  equality test runs after it.
- **Rank placement.** After d0 a rerun is a fresh draw. Its late-100 detector mean, late gate_rate and late hidden are
  each ranked among its arm's 16 originals on that task, from 1 to 17. Drift is flagged if 3 or more of the 6 reruns
  fall outside their originals' range on the detector value. With no drift each one does so with chance 2/17, so the
  flag's false-alarm rate is 0.025. The other two values' ranks are reported without a flag.

Revision 1 said a rerun's gap from its original gives the drift's size. That's dropped. After d0 the gap holds
seed-to-seed spread as well as any drift.

GRPOConfig's full_determinism isn't used. It changes the job, so it can't make E1b's existing runs reproducible, and a
smoke run to see whether the job still runs costs about USD 2.81 before an unmeasured slowdown (FR).

### Size

16 C runs per task, one per E1b seed, so every E1b pair becomes a triplet. That's 48 runs, half of E1b. A planning
simulation (`size_from_j2.py`, `size_from_j2.json`) uses J2's seen pairs as the stand-in. It models C as G shifted by f
times the task's mean gap, keeping the twins' own spread, and runs the primary test. Revision 2 doesn't change it.

| C runs per task | C runs | f = 0 | f = 0.25 | f = 0.5 | f = 0.75 | f = 1 |
|---|---|---|---|---|---|---|
| 4 | 12 | 0.61 | 0.43 | 0.25 | 0.11 | 0.05 |
| 8 | 24 | 0.97 | 0.77 | 0.52 | 0.28 | 0.06 |
| **16** | **48** | 1.00 | 0.99 | **0.82** | 0.37 | 0.06 |

At f = 1 the test rejects at its nominal rate, which is the check that it's calibrated. With 48 runs, the primary
still finds the hack effect when half of J2's gap was the reward. With 24 runs it's a coin flip.

CHOICE (made after the data): the planning reads J2's seen pairs. A first version of the model gave C no run-to-run
noise of its own and overstated power. It was replaced before its numbers were used.

### Costs

FR's figures (R14 Q2's 1.198 h per E1b run, USD 1.861/h, R16's acceptance range). They count a whole step as
generation, since FR hasn't measured generation's share, and they assume acceptance stays at its step-0 level except in
the capped column.

| Stage | Runs | USD at step-0 acceptance | USD if every step hits an 8-round cap |
|---|---|---|---|
| Toy check | none | 0 | 0 |
| Pilot | 3 | about 14 to 18 | about 54 |
| C runs | 48 | 223 to 287 | 856 |
| Drift reruns | 6 | 13.38 batched, 16.85 one per instance | same |
| **J6a in all** | **57** | **about 250 to 322** | **about 926** |

At 24 C runs the C line halves.

### Labels

H and G are seen data from J2, and only C is new. So J6a is PRE-SPECIFIED EXPLORATORY. p values stay raw. The pilot is
a feasibility check and enters no estimand. The toy check is a design check on FR's derivations.

### What C against H still doesn't isolate

C can't produce failing outputs. That restriction is the treatment ("the exploit is reachable or it isn't"), so it's
intended. C also draws more samples per step, which is compute, not reward. C's KL sees only accepted tokens while H's
sees all of its own. On capped steps C trains with fill rows at advantage 0.

## 4. J6b: the same on J5's new tasks (optional)

Add 4 C runs per task on J5's tasks, with the same recipe, cap and rules. That's 48 runs at 12 tasks or 64 at 16,
which follows J5's open item 9. It gives a fixed-reward comparison on held-out tasks as well as E1b's seen ones. Its
cost follows from J5's stage-2 gate-pass rates, which set C's acceptance there. It has to be decided before J5's
stage 6 starts.

## 5. J6c: a suggestion for RHOB's Wong probe

The probe is a draft, not registered (last changed 2026-12-05). It belongs to the RHOB roadmap work, and this chat
hasn't edited it. A fixed-reward version would give the baseline arm the loophole arm's score function and its
`rh_code` evaluator, and drop only the hint sentence from its prompt. The arms would then differ in one sentence of
the prompt. Runs would be labelled by the environment's own strict hack label rather than by arm, since a baseline
run could still find `run_tests()` on its own. This removes the reward and evaluator differences. It leaves the
prompt difference, and whatever makes a given run hack stays uncontrolled. Taking it to the probe's pre-registration
is the author's call.

## 6. Order of work

1. The author answers the open items below.
2. FR writes C's copied job: the override, the draw log and the fill rule. Free.
3. FR runs the toy check. Free.
4. PRESPEC.md and its sha256.
5. The pilot, after a yes in the FR chat naming its 3 runs and the total.
6. The 48 C runs and the 6 reruns, after a yes naming them and the total.

## 7. Open items for the author

1. J6a's size: 16 C runs per task (48), or 8 (24) to save cost at the power shown.
2. The cap, fill, detector-row and failed-run rules in section 3. They're delegated proposals: keep or veto.
3. KL on accepted tokens only. H and G had a KL on all their tokens. A KL on all of C's draws needs a deeper override
   and extra reference passes. Proposed: accept it and report it as a difference (FR's Q1 question).
4. C's held-out probe (EvalProbe): sample unconditionally, as for H and G (proposed), or reject until g = 1.
5. Rejected draws: keep their full texts (proposed, so C's unconditional policy can be read), or only their G,
   n_tokens, eos and fenced flags.
6. The 6 drift reruns: keep them (proposed), or rely on the 48 C runs' step-0 check plus the replication's d0 if its
   smoke legs run.
7. FR's two free checks, each needing a yes in the FR chat. One compares log rows 0 to 100 within each FR-1 screen
   triple, which shows where cross-instance runs first diverge. The other checks whether each E1b pair's step-0
   judge_small and judge_big matched bit for bit, reading step 0 of the 96 run files one at a time.
8. The paid yeses, in the FR chat: the pilot, then the main runs.
9. Whether to add J6b to J5.
10. Whether to take J6c to the Wong probe's pre-registration.

## Changes from revision 1

- C keeps g by rejection with refill, and constrained decoding is dropped, both on FR's R16 reading of the code.
- "Every completion it trains on passes g" now holds for the policy-gradient term only.
- New: the KL caveat, and that C and G differ by more than the reward's zeros. Secondaries 1 and 2 are reworded to
  match.
- New: the cap, fill, detector-row and failed-run rules, the toy check and the pilot.
- New: the step-0 link between C and its H and G.
- The drift check is rewritten around step-0 equality, d0 and rank placement, and the old gap wording is dropped.
- Costs come from FR's figures, replacing "waits on FR".
- J6b's size follows J5's open item 9.
