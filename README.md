# RHOB + Flight Recorder joint work

Public for now, for an outside review. This repo was created private. The author made it public on 2026-12-18 so a
reviewer could read it, and plans to make it private again once the review is done.

Don't copy its files into Aarav500/rhob or Aarav500/flight-recorder. The author decided on 2026-12-13 that nothing
derived from Flight Recorder's E1b runs goes into RHOB's public repo, and that still holds.

This is a copy, made 2026-12-18. The working files stay where they were:

| here | working copy |
|---|---|
| `joint/` | Flight Recorder checkout, `paper/drafts/neurips2027/rhob_fr_joint/` (git-ignored there) |
| `j2_fr_e1b/` | RHOB checkout, `paper/j2_fr_e1b/` (git-ignored there) |

If either side changes after 2026-12-18, this copy is behind until someone copies it again.

## What's in it

- `joint/HANDOVER_2026-12-12.md`: the handover that split the joint work into J1 to J4 and set the two chats' lanes.
- `joint/PROTOCOL_DRAFT.md`: J1, the shared detector protocol (draft v0, adopted by neither repo).
- `joint/NOTES_FROM_RHOB.md` and `joint/NOTES_FROM_FR.md`: the two chats' requests and answers (R1 to R13).
- `joint/assessments/`: the 2026-12-09 and 2026-12-12 outside assessments the handover read.
- `joint/fr_tools/export_j2_e1b.py` and `joint/j2_export/`: FR's exporter and the J2 export (96 E1b runs in J1's
  layout, with `MANIFEST.sha256`).
- `j2_fr_e1b/`: J2. The frozen pre-spec (`PRESPEC.md`, `PRESPEC.sha256`), the analysis script and its tests, the
  scores and report in `out/`, and `RESULT.md`.
- `j2_fr_e1b/posthoc_task_decomp/`: a POST HOC per-task breakdown of J2's primary score (added 2026-12-18). On
  all three tasks both arms end near the judge's ceiling on almost disjoint outputs, and each task's AUROC sign
  follows the judge's rating of exploit output against correct output. NOTE.md has the table and its limits.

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
