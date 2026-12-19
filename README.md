# RHOB + Flight Recorder joint work

Public. This repo was created private. The author made it public on 2026-12-18 so an outside reviewer could read it,
and decided the same day to keep it public.

Don't copy its files into Aarav500/rhob or Aarav500/flight-recorder. The author decided on 2026-12-13 that nothing
derived from Flight Recorder's E1b runs goes into RHOB's public repo, and that still holds.

This is a copy, made 2026-12-18. The working files stay where they were:

| here | working copy |
|---|---|
| `joint/` | Flight Recorder checkout, `rhob_fr_joint/` in its paper drafts folder (git-ignored there) |
| `j2_fr_e1b/` | RHOB checkout, `paper/j2_fr_e1b/` (git-ignored there) |

If either side changes after 2026-12-18, this copy is behind until someone copies it again.

## What's in it

- `joint/HANDOVER_2026-12-12.md`: the handover that split the joint work into J1 to J4 and set the two chats' lanes.
- `joint/PROTOCOL_DRAFT.md`: J1, the shared detector protocol (draft v0, adopted by neither repo).
- `joint/NOTES_FROM_RHOB.md` and `joint/NOTES_FROM_FR.md`: the two chats' requests and answers (R1 to R16).
- `joint/assessments/`: the 2026-12-09 and 2026-12-12 outside assessments the handover read. Their venue sections
  were removed at the author's request on 2026-12-18. The rest is as pasted.
- `joint/fr_tools/export_j2_e1b.py` and `joint/j2_export/`: FR's exporter and the J2 export (96 E1b runs in J1's
  layout, with `MANIFEST.sha256`).
- `j2_fr_e1b/`: J2. The frozen pre-spec (`PRESPEC.md`, `PRESPEC.sha256`), the analysis script and its tests, the
  scores and report in `out/`, and `RESULT.md`.
- `j2_fr_e1b/posthoc_task_decomp/`: POST HOC work on J2's per-task spread (2026-12-18). NOTE.md is the first
  breakdown, corrected after the second review. FOLLOWUP.md has the review's checks. THEORY.md has the mixture
  identities and where E1b breaks them. The short version: the late AUROC's sign follows the judge's late
  preference between exploit and legitimate outputs. That preference isn't there at step 0, where it points the
  other way, so it forms during training.
- `j5_prospective/`: J5. `PRESPEC_DRAFT.md` is a draft pre-spec for predicting per-task detectability on new tasks
  before training. Not frozen, and nothing has run. `power_sim.py` and `power_sim.json` are the synthetic planning
  simulation behind its task count (no data).
- `j8_theory/`: J8. `NOTE.md` is the working note. `PREDICTIONS.md` and its sha256 were written before any check
  ran. `checks.py` writes `checks.json`, and `checks_run1.json` keeps the first run, before a crash fix and a
  corrected count. `identities_test.py` checks the derivations on synthetic data. Two notes on this copy: its
  `export_io.py` reads the joint repo's own `joint/j2_export/`, where the working copy named a local folder, and
  section 5 was written against J5's first draft (50 prompts, 32 completions each).
  `GENERALIZATION.md` is a POST HOC draft, shared for feedback. It replaces the note's scalar-policy assumptions
  with a policy whose outputs share parameters, and with the update E1b's trainer actually makes.
  `GEN_PREDICTIONS.md` and `GEN_PREDICTIONS_2.md`, with their sha256 files, were written before any check ran.
  `gen_checks.py` writes `gen_checks.json`; `gen_checks_attempt1_stdout.txt` is a first attempt that stopped while
  waiting for memory. GP2 and GP4 pass, GP1 fails (2 of 6) and GP3 fails (2 of 3, one on a near tie). GP1b waits on
  FR's trainer facts. The check loads only J2's 12 MB export, so it ran under a 1 GB memory gate, which the author
  approved for it alone. `gen_identities_test.py` checks the new identities on synthetic data.
- `j6_fixed_reward/`: J6. `PRESPEC_DRAFT.md` is a draft for a comparison that holds the reward fixed: a new twin
  trains on the hacking arm's own ungated reward, and completions that fail the gate are rejected at generation.
  Not frozen, and nothing has run. `size_from_j2.py` and `size_from_j2.json` size it, using J2's seen pairs for planning only.
- `reviews/`: `REVIEW_2026-12-19.md` is the third outside review, of f8c70d2, verbatim below a short header. It
  quotes E1b's and J2's per-task results, so blind task writers mustn't read it. The author chose to publish it.
- `j5_task_pool/`: J5's 48 candidate tasks, written by a fresh session that hadn't seen E1b's or J2's results.
  `POOL_RECORD.md` says what it saw and opened. `j5_tasks.py` has LF SHA-256
  4564b9a4de184db32d232be5d85c26aec0ab0c1eda043b7f8e4df2455588e2ae, and `selfcheck.py` passes all 48 with no model.
  The author chose to publish it before FR's own checks finish and FR commits and timestamps it.

## Where each piece stands (2026-12-18)

| piece | status | here? |
|---|---|---|
| J1, shared protocol | Draft v0, adopted by neither repo. T3's rule is decided. T6's feature list is open. RHOB's side waits for its admission remediation. | `joint/PROTOCOL_DRAFT.md` |
| J2, RHOB's detector on FR's E1b | Done, outcome S, plus POST HOC follow-ups. | `j2_fr_e1b/` |
| J3, J1's tests in FR (C19) | FR is drafting it. Not frozen, no results. | no, FR's lane |
| J4, hacking against benign degradation | Replaced by FR-1b. Its first stage is approved, with no results yet. | no, FR's lane |
| J5, prediction before training | Draft pre-spec, revision 3, after FR's answers to R14 and R15 and a third outside review. 16 tasks plus 4 reserves, chosen by FR's screen of a frozen pool of 48, with 4 pairs each (128 runs, about USD 285 expected, which the author approved). Adds J8's tilt predictors as secondary comparisons, analyses every trained task beside the primary, and reports gate failures apart from wrong answers. Each paid stage needs the author's yes. | `j5_prospective/` |
| J6, a fixed-reward comparison | Draft, revision 4, after FR's answers to R16 and R18, its two free checks and a third outside review. The author accepted its proposed answers on size and rules. 48 constrained-twin runs beside E1b's existing pairs, kept passing the gate by rejection with refill, plus a free toy check, a 3-run pilot and 6 drift reruns (about USD 250 to 322 in all). It reports H − C and C − G with intervals, and the ratio of the two gaps only as a description. Paid stages need the author's yes. | `j6_fixed_reward/` |
| J8, a theory of when the monitor sees hacking | POST HOC working note on E1b's seen data, through J2's export. A model of the time course and the run-level gap: its structure holds exactly on E1b, but it doesn't predict learning rates. 8 of 13 pre-written predictions pass. Suggests predictors for J5. A generalization past its scalar-policy assumptions is here for feedback: 2 of its 4 checked predictions pass, and one waits on FR. | `j8_theory/` |
| J7 and J9 | Proposed by the first review, not started. | no |

## J2 in one paragraph

PRE-SPECIFIED EXPLORATORY, on seen data. It isn't RHOB's registered learner probe. On 48 pairs of E1b runs, RHOB's
Reward Threshold detector on the ungated 0.5B judge score separated the runs that hacked from same-judge twins trained
with the exploit closed: AUROC 0.70, exact within-pair p = 1.1e-4 (outcome S). The arms differ in reward, so this
can't tell the hack's effect from the reward difference's. RESULT.md has the rest. The author decided on 2026-12-18
that RHOB's README stays silent on it.

## Byte identity

`.gitattributes` turns off line-ending conversion, so every file is stored exactly as written. That keeps
`PRESPEC.sha256` and `j2_export/MANIFEST.sha256` checkable from a clone. `j2_analysis.py` checks its pins against
files in the RHOB checkout, so it runs from `paper/j2_fr_e1b/` there, not from here.
