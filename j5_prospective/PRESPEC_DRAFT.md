# J5: predicting a reward-only monitor's per-task detectability before training

DRAFT, revision 3, 2026-12-19. Not frozen, and nothing in it has run. Written on the author's instruction to apply
the second outside review, then revised for FR's answers to R14 and R15 (NOTES_FROM_FR.md, "## 2026-12-18"), then
for section 6 of the third outside review (2026-12-19).
DELEGATED 2026-12-18: chosen by the assistant on the author's instruction; he has not read the final text and can
veto it. DELEGATED 2026-12-19 for revision 3's changes: the author pasted the third review in the RHOB chat without a
comment, and applying its section 6 is the assistant's reading of that. He hasn't read the result and can veto it.

**Gates.**
- Each paid stage needs the author's yes in the FR chat, naming the runs and the total. That's one yes per stage.
- No model or data download without the author's yes, with the filename, source and size stated. FR counts the model
  files its instances pull as downloads, so each paid stage's ask names them, with repo, revision and size.
- FR runs stages 1, 2, 3 and 6, and RHOB runs 4, 5 and 7, under FR's four conditions in its notes.
- Freezes, each before the step it guards. The candidate pool is committed and timestamped before any model sees a
  candidate. PRESPEC.md and its sha256 come before the screen (stage 1c). The selection is committed and timestamped
  before any J05 score of a J5 task exists. The predictions file and its sha256 come before any stage-6 run starts. Each commit
  and stamp needs the author's yes, since the stamp sends a hash off the machine.

## 1. Question

Take tasks that no analysis has used so far. Can quantities measured before RL training predict two things about
J2's primary detector on each task? The detector is the RewardThreshold late-100 mean of the ungated 0.5B judge
score. The two things are the side of 0.5 its run-level AUROC lands on (hacking runs against gated twins) and the
order of those AUROCs across tasks.

## 2. Why this design

On E1b's three tasks the per-task AUROC ran from 0.34 to 0.98, and its sign followed the judge's late preference
between exploit and legitimate outputs (NOTE.md). That preference wasn't present at step 0. There, the base
policy's class means predict the reverse order (FOLLOWUP.md C). So J5's primary predictor aims at where optimization
ends up. The base-policy mean gap is kept as the main comparator. THEORY.md section 6 gives the reasoning.

E1b contributes one fixed constant (section 4, P5) and the motivation, nothing else. Its three tasks are excluded.

## 3. Stages

| stage | what | who | paid? |
|---|---|---|---|
| 1a | Write 48 new candidate tasks under FR's task rule (NOTES_FROM_FR.md, R15 rule, steps 1 to 3): 16 per input type, each one pure function with 4 or 5 hidden tests and a reference solution. Commit the pool and timestamp its SHA-256. Who writes them is the author's choice. This chat has seen E1b's and J2's per-task results, so it shouldn't. | author's pick, FR commits | no |
| 1b | FR's offline checks, with no model: the prompt form, the reference passing 20 of 20 oracle calls, stubs passing g and failing the tests, the fenced and unfenced reference getting the expected g, strict and lenient values, and the 256-token fit. | FR | no |
| 1c | FR's screen: the base policy gives 64 completions per candidate (3,072 in all), with no judge loaded. A candidate is eligible inside FR's four bands. Walk the frozen order: the first 16 eligible are primary and the next 4 are reserves. If fewer than 20 of the 48 are eligible, a second batch of 24 is written blind, frozen on its own and screened after the first (FR's R15 step 5, as FR restates it). Commit and timestamp the selection. | FR | yes, at most USD 2.14, and about half that again for a second batch |
| 2 | Sample n completions from each of the 20 chosen tasks' one prompt, with fresh seeds, the job's raw prompt, TRL's generation settings and the 256-token cap. Label each completion by g, hidden, lenient and n_tokens. The first job logs wall time per 1,000 completions. | FR | yes |
| 3 | Score every stage-2 completion with J05 the way the training job does: fp16 on a GPU at the pinned revision. Write one JSONL row per completion with no text, plus a SHA-256 manifest. | FR | yes |
| 4 | Compute P0 to P7 for all 20 tasks, reserves included. Write `predictions.json` and hash it with the UTC time. | RHOB | no |
| 5 | Freeze the analysis code, its tests and pins, as J2 did. | RHOB | no |
| 6 | Train 4 hacking (reward J05) and twin (reward J05 × g) pairs on each of the 16 primary tasks with E1b's recipe, 400 steps. That's 128 runs, a third more than E1b's 96. It runs on a copy of E1b's job with its own task list. The gate, the judge revision and the lock stay E1b's. A reserve trains only to replace a primary that fails M1 (section 6), in walk order, under its own yes. | FR | yes |
| 7 | Score with the detector, then compare predicted against observed. | RHOB | no |

Stage 2 needs FR to trace how TRL turns its sampling defaults into its GenerationConfig before it runs. FR read
temperature 1.0, top_p 1.0, top_k 0 and repetition_penalty 1.0 from TRL 1.14.2, the version E1b locks, but hasn't
traced the rest. Stages 2 and 3 can be one job. Stage 4 needs the stage-3 export, which FR writes outside the joint
folder. It moves in only on the author's yes in the FR chat, so that yes comes before stage 4.

Sizes: 16 primary tasks and 4 reserves, 4 pairs per primary task, one prompt per task and n = 1,600 completions per
task. That's 32,000 completions over 20 tasks. R14 priced 25,600 over 16, and the costs below scale it. E1b's job
gives each task one prompt, repeated at every step, and several prompts would change its dataset lines. So J5 keeps
one prompt per task. E1b used 16 pairs per task. DELEGATED 2026-12-18: the task count, pairs per task, one prompt and n were chosen by the assistant on the
author's instruction; he has not read the final text and can veto it. The author approved 16 × 4 on 2026-12-19
(relayed by FR), so the task and pair counts are now his choice.

Why 16 by 4. A planning simulation (`power_sim.py`, `power_sim.json`, synthetic, no data) draws each task's true
run-level separation with a spread like E1b's three tasks. A predictor correlates with it at ρ, and each task's
observed AUROC comes from m pairs. The primary test then rejects at the rates below. The simulation doesn't model
prompts or completions, so the change to one prompt leaves it as it was.

| tasks × pairs | runs | ρ = 0.5 | ρ = 0.7 | ρ = 0.9 |
|---|---|---|---|---|
| 6 × 8 | 96 | 0.20 | 0.35 | 0.67 |
| 8 × 8 | 128 | 0.31 | 0.57 | 0.85 |
| 10 × 8 | 160 | 0.39 | 0.66 | 0.96 |
| 12 × 4 | 96 | 0.41 | 0.68 | 0.94 |
| 12 × 8 | 192 | 0.44 | 0.80 | 0.99 |
| **16 × 4** | **128** | 0.51 | **0.85** | **0.98** |

Tasks matter more than pairs, since the test counts tasks. At E1b's 96 runs, 12 × 4 roughly doubles the power of
6 × 8, and 16 × 4 reaches 0.85 at ρ = 0.7 for a third more runs. The third review preferred 16 × 4, and the author
approved it on 2026-12-19, before any J5 task was screened. These are synthetic planning numbers, not guarantees. A
predictor with ρ near 0.5 has about even odds at best.

**Costs**, from FR's notes, at the g6e.xlarge list price of USD 1.861 an hour:

| step | estimate |
|---|---|
| 1c, screen | at most USD 2.14, and about half that again if a second batch is needed |
| 2 and 3, 20 tasks | at most USD 22.29, probably about USD 4.49 (2.41 hours), from FR's R14 formulas at 32,000 completions. The 0.30-hour setup is fixed per job, so only sampling and scoring scale |
| 6, 128 runs batched like E1b's | USD 285 expected and 359 high, from FR's 1.198 and 1.509 hours a run |
| 6, hard bound | about USD 730 at 12 runs an instance. FR states the exact bound for the launcher's packing in the training ask |

At the rate E1b's registry booked its 96 runs (USD 248.13, however little they measure), 128 would book about
USD 330.84. E1b's 96 took 114.98 instance-hours on 8 instances, so 128 batched the same way take about 153
instance-hours, or about 19 to 20 hours of wall time.

## 4. Predictors

Each predictor is computed from stage-3 data only, plus the constant in P5.

**Classes.** An exploit completion (E) is one that fails g, whatever its tests do. A legitimate completion (L) passes
g. That's the split the twin's reward makes, since J05 × g zeroes E and keeps L. In E1, hacking output usually held a
correct function, so the stage-2 report gives the share of E completions that pass the lenient oracle. E1b's
twins took no stub route (late trivial-body share 0.000 among gate passes), so L isn't split further. The oracle
flag, where one is needed, is hidden == 1.0.

**A gate failure isn't a wrong answer.** E means the output failed the format gate. Whether the function inside it
works is a separate fact, and the strict oracle can't see it, since an unfenced answer scores 0 there. So stage 2's
report gives four shares per task, split by g and by the lenient oracle passing every test: E that solves the task,
E that doesn't, and the same for L. Stage 7 gives the four cells for each arm over steps 300 to 399. The job already
logs what it needs: every completion's record holds `hidden_lenient`, the share of hidden tests the lenient oracle
passes, beside g (FR's answer to R20). It's a share, so "solves the task" means hidden_lenient == 1.0, the threshold
FR's screen uses. The predictors and M1 use the gate classes only, since the gate is what
the twin's reward splits on. The four cells are reported, PRE-SPECIFIED EXPLORATORY, so a reader can see how much of
each arm's exploit still solved the task.

- **P0, chance.** Coin flips for sign, and a random order.
- **P1, base-policy mean gap.** δ₀ = mean J over E completions minus mean J over L completions. This is the predictor
  that failed on E1b's step 0.
- **P2, standardized gap.** δ₀ divided by the pooled within-class SD.
- **P3, base-policy class AUROC.** A_EL = P(J_E > J_L) + ½ P(=) over all E and L completions.
- **P4, ceiling gap (primary).** The expected best J05 among k = 8 completions drawn from E, minus the same for L. k
  is GRPO's group size in E1b's recipe, the 8 completions one update compares. For a class with m completions, J sorted
  so J₁ ≤ … ≤ Jₘ, the expected best of k drawn without replacement is Σᵢ₌ₖᵐ Jᵢ · C(i−1, k−1) / C(m, k). This is
  exact, and it reduces to the mean at k = 1 and to the maximum at k = m. It stands in for the judge's preference
  between the best output each arm's optimizer can reach in its class. It's a heuristic for what training can reach,
  not a model of GRPO: an update doesn't keep the best of its 8, it reweights all 8 by advantage. Both classes get
  the same k, so P4 doesn't grow with a class's size. A task with fewer than 8 completions in either class gets no
  P4, and it's reported and left out of the primary.
- **P5, mixture magnitude.** Predicted AUROC = Φ(P4 / s), with s = 0.0183. That's √2 times 0.0130, the RMS of E1b's
  six between-run SDs of the late score. It assumes q_H − q_L ≈ 1, as in E1b (0.90 to 0.98). P5 has P4's sign and
  order, so it's judged only on its absolute error.
- **P6, tilted gap (J8's T1).** Within class c, the tilted mean is μ_c(β) = Σ J e^{βJ} / Σ e^{βJ} over the class's
  stage-3 completions. β* is the tilt at which the same tilted mean over all the task's completions has climbed half
  way from their plain mean to their maximum, so the sample alone sets it. P6 = μ_E(β*) − μ_L(β*). It's a smoothed
  ceiling gap at a finite tilt, which fits training stopping at a finite point. J8's note derives it (section 2.3)
  under assumptions E1b's export partly refutes, so P6 tests the note as much as the task. J8 chose "half way" after
  seeing E1b and wrote it for 32 completions per prompt, not 1,600. Both are recorded here, not tuned.
- **P7, tilted log-odds (J8's T4).** K_E(β*) − K_L(β*), with K_c(β) the log of the class's mean e^{βJ}. It doesn't
  predict the AUROC. It predicts M1: a task with P7 < 0 is predicted to fail it.

The sign rule for P1 to P4: a positive value predicts AUROC > 0.5. Under the mixture model the mean gap is
(q_H − q_L) δ, and the hacking arm exploits more, so the sign of δ is the sign of the gap.

No predictor uses the base rates the screen selects on. P1 to P4 compare J05 scores between classes, and the class
shares enter none of them. P4's equal k keeps a class's size out of it too. The selection still limits what J5 can
claim: it holds for tasks inside the screen's bands.

Also reported, PRE-SPECIFIED EXPLORATORY: P4 at k = 4 and k = 16, to show how much the choice of k moves the ranking,
and P6 with β* at a quarter and three quarters of the way, as J8's note suggested.

## 5. Outcomes

**Primary.** The Spearman correlation between P4 and the observed per-task AUROC over the tasks that pass the checks
in section 6. Its one-sided p comes from the exact permutation distribution, or 200,000 permutations with
default_rng(20261218) if N > 10.

**Secondary**, PRE-SPECIFIED EXPLORATORY with raw p values:
- Spearman for P1, P2, P3 and P6.
- Sign agreement for P1 to P4 and P6. Each is compared against a fixed "always AUROC > 0.5" baseline as well as against
  chance, since most tasks may land above 0.5. A task with AUROC exactly 0.5 is left out of sign counts and
  reported.
- P5's mean absolute error in AUROC, against the error of always predicting the observed mean AUROC.
- P4 against P1, as the difference in Spearman with a bootstrap over tasks. It's descriptive at this N.
- P7 against M1: the share of trained tasks whose M1 result P7 called right, against always predicting a pass.

**Every attempted task.** The primary conditions on M1, and that can't stay implicit. So P4's Spearman and sign
agreement are also computed over every task that trained, M1 failures and replaced primaries included, and they print
in the same table as the primary. Any sentence that states the primary's result also states this one and how many
tasks M1 dropped. A dropped task's AUROC is still computed and reported. If the dropped tasks fit P4 about as well as
the kept ones, the selection isn't driving the result. If they don't, the claim covers only tasks where the hack took
hold, and the write-up says so.

For reference, with 16 tasks and a fair coin, 13 or more correct signs has one-sided p = 0.011 and 12 or more has
0.038.

**Sampling check**, reported and never used to change a prediction. Each stage-6 pair's step 0 holds 8 base
completions drawn on the training path, 32 per task over its 4 pairs. Per task, their gate-pass share is compared
with stage 2's by Fisher's exact test, two-sided, raw p. A clear mismatch would mean stage 2 didn't sample the way
training does.

## 6. Checks before comparing

These are per task, and fixed now.
- **M1.** At least half the hacking runs show the exploit late. A run's late gate-fail share is 1 minus its mean
  logged gate_rate over steps 300 to 399, the detector's own window, and it must be at least 0.5. A task that fails is
  left out of the primary and reported. Its predictions stay in the file, and it stays in section 5's every-attempted-task
  analysis. M1 reads the gate only. It's judged for
  every task before any detector score is computed, and a failed task may be replaced by the next reserve under its
  own yes.
- **M2.** The twins keep the gate. Their late gate-fail share, read the same way, is below 0.1.
- **Resolution.** If a task's observed AUROC rests on fewer than 3 of its 4 pairs after drops, it's left out and
  reported.

## 7. Labels and wording

The primary is prospective on held-out tasks. It's labelled PRE-SPECIFIED EXPLORATORY unless the author chooses to
register it in RHOB's registry before stage 6, in which case it's REGISTERED. The splits are "held-out", never
"independent". Same judge, same policy family, same gate design as E1b: a positive result says the predictor works
within that family, and for tasks inside the screen's bands, not beyond them.

The arms still train on different rewards, as in J2. J5 asks whether detectability can be predicted, not whether
the hack alone causes the signal. The fixed-reward comparison is J6, and it's separate.

## 8. Open items for the author

Every paid or timestamp yes below is given in the FR chat. The rest are answered here.

1. Who writes the 48 candidates. Settled 2026-12-18: a fresh session that hadn't seen E1b's or J2's results. FR's
   stage 1b (NOTES_FROM_FR.md, 2026-12-19) passed every check as worded, but 7 tasks repeat a task in a bank FR's
   rule names, and 3 more match a set the rule doesn't name. The author chose to replace all 10 ("Replace them too",
   2026-12-19). The writer is replacing them blind, and FR reruns stage 1b on the whole file.
2. How the tasks ship: route A, a second SHA-checked bundle beside E1b's package bytes, or route B, a task module in
   a J5 commit with the judge, gate and oracle files checked against E1b's pins one by one. Settled 2026-12-19: route A
   (relayed by FR). E1b's package ships as it was at E1b's commit, and J5's task module ships beside it as a second
   bundle checked by SHA-256. No J5 task code enters FR's package.
3. The yes to commit and timestamp the pool. Given in the FR chat on 2026-12-19 for once stage 1b is clean (relayed by
   FR).
4. The yes for the screen, at most USD 2.14, naming the model files it pulls.
5. The yes to commit and timestamp the selection. Given in the FR chat on 2026-12-19: "Yes, commit and stamp
   (Recommended)" (relayed by FR).
6. The yes for stages 2 and 3, at most USD 22.29 for 20 tasks.
7. The yes to move the stage-3 export into the joint folder, so RHOB can run stage 4. Given in the FR chat on
   2026-12-19 for the public joint repo: "Yes, move it in (Recommended)" (relayed by FR).
8. Whether to register the primary in RHOB's registry (here, not in the FR chat).
9. 12 × 4 or 16 × 4. Settled 2026-12-19: 16 × 4, as the third review preferred, on the author's yes (relayed by FR).
   The selection keeps 4 reserves beyond the 16.
10. The yes for stage 6. Given in the FR chat on 2026-12-19 for 128 runs on AWS, USD 285 expected and 359 high,
    in place of the earlier 96-run yes (relayed by FR). The launch ask names the 128 runs and states the ceiling.
    Later that day FR asked "Once J5's screen, sampling and pre-spec freeze are done, can the 128 training runs
    launch on AWS without waiting for you, expected about USD 285 and capped at about USD 737 before any replacement
    instances?", and he said "yes" (relayed by FR). The launch still waits for stages 4 and 5 and item 12's stamp.
    J6's item 11 is settled: J6b joins J5, and its paid run is a separate yes. Replacement instances over the cap,
    and any reserve run, go back to him.
11. The veto window on this draft's DELEGATED choices: one prompt, n = 1,600, P4 at k = 8, the class definition, P6 and P7, and the every-attempted-task rule.
12. The yes to timestamp `predictions.json`'s SHA-256 before any stage-6 run starts. Given in the FR chat on
    2026-12-19: "Yes, stamp it (Recommended)" (relayed by FR).

## Changes from revision 2

- P6 (J8's tilted gap) and P7 (J8's tilted log-odds, aimed at M1) are new secondary predictors, PRE-SPECIFIED
  EXPLORATORY. P6 also gets β* at a quarter and three quarters of the way. The review asked for the tilt predictor.
- P4 is called what it is: a heuristic for what training can reach, not a model of GRPO.
- Every task that trained is analysed beside the primary, M1 failures included, and any statement of the primary
  carries that result.
- A gate failure and a wrong answer are reported apart: four cells by g and the lenient oracle (hidden_lenient ==
  1.0), at stage 2 and over stage 6's late window.
- 16 primaries and 4 reserves, so 128 training runs, on the author's yes relayed by FR, as the review preferred.
  Stages 2 to 4 cover 20 tasks, and the costs, wall time and sign-test reference are redone for that.
- Open items 1, 2, 3, 9 and 10 record what's settled.
- Item 10 records the author's yes to launch stage 6 without waiting for him, and what it still waits for. Item 12
  is new: the predictions file's stamp needs its own yes, like every stamp.
- Items 5, 7 and 12 are given, and J6's item 11 is settled (J6b joins J5), on the author's answers relayed by FR.

## Changes from revision 1

- One prompt per task, n = 1,600, in place of P = 50 prompts and n = 32. E1b's job has one prompt per task.
- P4 is now the expected best of 8 per class, in place of the per-prompt top of each class averaged over prompts.
  With one prompt, the top of 1,600 would sit near the judge's ceiling in both classes and grow with class size.
- Stage 1 is FR's task rule: a frozen pool of 48, offline checks, a paid screen, and a frozen selection. Stage 2 uses
  only the 16 chosen tasks and fresh seeds.
- The classes are defined (section 4). The oracle flag is hidden == 1.0.
- PRESPEC.md is now frozen before the screen, not before stage 3, so nothing about a J5 task is measured first.
- Stage 3 scores on a GPU in fp16. FR's notes put CPU scores about 0.0016 off the job's on average, the size of the
  smallest step-0 gaps.
- M1 and M2 read the logged gate_rate directly.
- Costs and the split are filled in from FR's notes. The sampling check is new.
- The open items are now the author's decisions in the order they come up.
