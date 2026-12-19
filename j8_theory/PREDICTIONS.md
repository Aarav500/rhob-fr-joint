# J8: what the selection model predicts, written before the checks ran

Written 2026-12-18 between 21:20 and 21:24 UTC, before `checks.py` existed or any statistic below had been computed. Its
sha256 is in PREDICTIONS.sha256. The data are E1b's, which J2 and the post hoc follow-ups have already read, so
every check is POST HOC however it's ordered. This file only fixes what counts as a pass before the numbers exist.
NOTE.md section 2 derives the model. In short:

- **Share.** Each GRPO step moves the logit of an arm's exploit share by eta_s times D_t, where
  D_t = p(1 - p)(rbar_E - rbar_L) / s is the gradient of a single class logit under group-normalized advantages.
  p is the step's gate-fail share, rbar_c the mean training reward in class c, s the group's reward SD.
- **Climb.** The rewarded class's mean judge score rises by eta_c times (k_c / 8) v_c / s per step, where v_c is
  the class's within-group variance. The unrewarded class (the twin's gate failures) doesn't move by selection.
- **Clock.** Runs of one task and arm sit at different points of one climb curve, and that sets the between-run
  spread of the late score.

Predictions. "Model" means the model's own prediction. "Expect" means where I think the model fails, said in advance.

| id | prediction | pass if |
|---|---|---|
| P1 | The twin's share falls at close to the maximum rate on every task, since its drive is about -sqrt(p(1 - p)) whatever the judge does. | The step at which the pooled twin share first drops below 0.1 differs across the three tasks by less than a factor of 2. |
| P2 | The twin's share falls faster than the hacking arm's rises. | Over steps 0 to 49 the twin's change in pooled logit share is larger in size than the hacking arm's, on all three tasks. |
| P3 | Within the hacking arm, the share moves the way the drive points. | Over 20-step windows, the sign of the summed drive matches the sign of the change in the run's logit share in more than half of the windows where both are nonzero, pooled per task. |
| P4 | One learning rate drives the share in both arms. | The median per-run eta_s in the hacking arm is within a factor of 2 of the twin's, on each task. |
| P5 | Model: the twin's late share keeps falling, because mixed groups keep pushing it down. Expect: it doesn't, it sits on a floor. | Model passes if the twin's pooled share over steps 300 to 399 is below half its share over steps 200 to 299 on every task. |
| P6 | One learning rate drives the within-class climb in both arms' rewarded class. | The median per-run eta_c for the twin's passing class and for the hacking arm's failing class agree within a factor of 2, on each task. |
| P7 | Share and climb share a learning rate, as a tabular tilt would have it. Expect: they don't. | The median eta_s and eta_c of an arm agree within a factor of 2, on each task and arm. |
| P8 | Lock-in. Inside the hacking arm, the late gate-failing outputs outscore the late passing ones, on every task, count_vowels included. | Late mean of J05 on the hacking arm's failing outputs minus its passing outputs is above 0 on all three tasks. |
| P9 | Starvation. The hacking arm's rare passing outputs score below the twin's passing outputs late. | Late mean of J05 on passing outputs, hacking arm below twin, on all three tasks. |
| P10 | Clock. Within a task and arm, runs with a higher late score have a lower late within-step judge SD. | Spearman of the two across the 16 runs is below 0 in at least 5 of the 6 task-arm cells. |
| P11 | The between-run spread is a lasting property of a run. | Spearman of the run means over steps 200 to 299 and 300 to 399 is above 0.5 in at least 5 of the 6 cells. |
| P12 | Within-run sampling noise is a small part of the between-run spread. | The estimated noise variance of a run's late mean is under 10% of the between-run variance, in every cell. |
| P13 | The run-level gap is the gap between the levels each arm's own class reached. | The hacking-minus-twin late gap and mu_E(hacking) - mu_L(twin) differ by under 0.005 on every task. |
