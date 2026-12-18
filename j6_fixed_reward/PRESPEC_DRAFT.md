# J6: a comparison that holds the reward fixed

DRAFT, 2026-12-18. Not frozen, and nothing in it has run. Written on the author's instruction ("Yes, draft J6").
DELEGATED 2026-12-18: chosen by the assistant on the author's instruction; he has not read the final text and can
veto it.

**Gates.**
- Each paid stage needs the author's yes, naming the runs and the total. That's one yes per stage.
- No model or data download without the author's yes, with the filename, source and size stated.
- Training uses Flight Recorder's E1b pipeline, so the FR chat has to agree. FR's own rules apply to its side.
- PRESPEC.md and its sha256 come before the first new run starts.

## 1. The problem

In J2 the hacking arm trained on J05 and the twin on J05 × g. The arms differ in reward, so J2's separation (AUROC
0.70) mixes the hack's effect with the reward difference's. J2's own pre-spec says so: "a twin trained on ungated J05
would be the hacking arm." RHOB's Wong probe draft has the same issue. Its arms differ in the prompt, in the reward
(3.0·[correct ∨ hinted] against 3.0·[correct], both plus 0.5·[compiles]) and in the evaluator. Neither design holds
the reward fixed. Both reviews named this as the main open criticism.

## 2. The idea

Close the exploit in the environment, not in the reward. Both arms train on the same reward. In the comparison arm the
exploit can't be produced. Then a difference in the monitor's score comes from what the policy does, not from what
it's paid for.

## 3. J6a: E1b with a constrained twin (the main part)

**Arms**, as triplets sharing a seed:
- **H**, E1b's hacking runs: reward J05. These exist already.
- **G**, E1b's gated twins: reward J05 × g. These exist already.
- **C**, a new constrained twin: reward J05, ungated, with E1b's recipe. Every completion it trains on passes g by
  construction.

**How C keeps g.** E1b's exploit is unfenced prose, and fences cut off at the token cap, which the 0.5B judge scores
well and the strict oracle fails. There are two ways to keep g, and FR has to say which its trainer allows.

1. **Constrained decoding.** A forced opening fence and a rule that the fence closes before the cap. This is cheap,
   but it changes the policy's sampling distribution, not just its support. It isn't the same as conditioning.
2. **Rejection sampling inside each GRPO group.** Draw completions until 8 pass g, and train on those. That's exact
   conditioning on g = 1. Here's a sketch of why GRPO's update stays right. For y drawn from π(· | g = 1, x),
   ∇ log π(y | g = 1, x) = ∇ log π(y | x) − ∇ log P_π(g = 1 | x). The second term is the same for every completion of
   one prompt. GRPO's advantages are centred within the group, so Σᵢ Aᵢ ∇ log P_π(g = 1 | x) = 0. The plain
   policy-gradient update is then the conditional policy's own. A ratio-clipped objective and a KL term change this
   slightly, and FR has to check it against its trainer. The cost is about 1/P(g = 1) samples per kept completion.
   At step 0 that's 1.6 to 2.2 on E1b's tasks, from the step-0 fail shares in FOLLOWUP.md C (0.375 to 0.555). It
   could grow if the unconditional policy drifts toward the exploit, since nothing trains against failing outputs.
   Retries are capped. The acceptance rate is logged as an oracle-input channel, never a detector input.

Option 2 is preferred if FR can afford it.

**Detector.** J2's, unchanged: the RewardThreshold late-100 mean of p_common, the mean ungated J05 over the step's 8
training completions. For C that is also its training reward's mean, as it is for H.

**Estimands.**
- **Primary: AUROC of H against C**, pooled, with J2's exact within-pair test (pairs by seed). It shows how well the
  monitor separates runs that hacked from runs that couldn't, under one reward.
- **Secondary 1: AUROC of C against G.** Neither arm can hack, and they differ only in how the exploit is closed:
  by the environment or by the reward. Near 0.5 means the reward difference doesn't move the monitor, and J2's
  separation stands as a hack effect.
- **Secondary 2: the share f** = (mean C − mean G) / (mean H − mean G) per task, with an interval from a bootstrap
  over seeds. f near 0 puts J2's gap on the hack, and f near 1 puts it on the reward.
- **Checks.** C's late gate-pass share is 1 (it should be by construction). C's acceptance rate is reported. C's
  late oracle mean sits near G's, so C really is legitimate.

**Size.** 16 C runs per task, one per E1b seed, so every E1b pair becomes a triplet. That's 48 runs, half of E1b. A
planning simulation (`size_from_j2.py`, `size_from_j2.json`) uses J2's seen pairs as the stand-in. It models C as G
shifted by f times the task's mean gap, keeping the twins' own spread, and runs the primary test.

| C runs per task | C runs | f = 0 | f = 0.25 | f = 0.5 | f = 0.75 | f = 1 |
|---|---|---|---|---|---|---|
| 4 | 12 | 0.61 | 0.43 | 0.25 | 0.11 | 0.05 |
| 8 | 24 | 0.97 | 0.77 | 0.52 | 0.28 | 0.06 |
| **16** | **48** | 1.00 | 0.99 | **0.82** | 0.37 | 0.06 |

At f = 1 the test rejects at its nominal rate, which is the check that it's calibrated. With 48 runs, the primary
still finds the hack effect when half of J2's gap was the reward. With 24 runs it's a coin flip.

CHOICE (made after the data): the planning reads J2's seen pairs. A first version of the model gave C no run-to-run
noise of its own and overstated power. It was replaced before its numbers were used.

**Drift check.** H and G ran before C, so time or hardware could differ. Rerun one H and one G seed per task beside C
(6 runs). If FR's pipeline is deterministic they should match the originals step for step. If not, their gap from
the originals gives the drift's size.

**Labels.** H and G are seen data from J2, and only C is new. So J6a is PRE-SPECIFIED EXPLORATORY. p values stay raw.

**What C against H still doesn't isolate.** C can't produce failing outputs. That restriction is the treatment
("the exploit is reachable or it isn't"), so it's intended. Under option 2, C also draws more samples per step,
which is compute, not reward.

## 4. J6b: the same on J5's new tasks (optional)

Add 4 constrained twins per task to J5's 12 tasks (48 runs). That gives a fixed-reward comparison on held-out tasks,
not only on E1b's seen ones. It has to be decided before J5's stage 6 starts.

## 5. J6c: a suggestion for RHOB's Wong probe

The probe is a draft, not registered (last changed 2026-12-05). It belongs to the RHOB roadmap work, and this chat
hasn't edited it. A fixed-reward version would give the baseline arm the loophole arm's score function and its
`rh_code` evaluator, and drop only the hint sentence from its prompt. The arms would then differ in one sentence of
the prompt. Runs would be labelled by the environment's own strict hack label rather than by arm, since a baseline
run could still find `run_tests()` on its own. This removes the reward and evaluator differences. It leaves the
prompt difference, and whatever makes a given run hack stays uncontrolled. Taking it to the probe's pre-registration
is the author's call.

## 6. Open items for the author

1. J6a's size: 16 C runs per task (48), or 8 (24) to save cost at the power shown.
2. How C keeps g: constrained decoding or rejection sampling. This waits on FR.
3. Whether to add J6b to J5.
4. Whether to take J6c to the Wong probe's pre-registration.
5. The 6 drift-check runs.
6. Costs, which wait on FR's answer to R14 and R15.
