# J5 candidate pool: record

## Who wrote it, and when

A fresh assistant session (Claude Code, model Opus 5.5) wrote this pool on 2026-12-18, on the author's instruction, which reached it through the author's coordinating session. The same session made revision 2 on 2026-12-19. That session hadn't seen E1b's or J2's per-task results, and it didn't open any file that holds them. The list of everything it opened is at the end.

The author chose to publish this pool folder in the public joint repo on 2026-12-19, before FR's commit and stamp. The coordinating session does that push. This session itself hasn't committed, timestamped, pushed or sent anything, and FR's commit and stamp still come later, after the author says yes.

## Current version and the superseded one

- **Current: revision 2, 2026-12-19.** LF SHA-256 of `j5_tasks.py`: `4564b9a4de184db32d232be5d85c26aec0ab0c1eda043b7f8e4df2455588e2ae`
- **Superseded: revision 1, 2026-12-18.** LF SHA-256: `b80345ad0e061efd4e487ccbb9ccb1d26ec842a83f912ed15fd44ddde46ccbb0`

"LF SHA-256" means the hash of the file's bytes as stored here, with LF line endings only; the file has no CR bytes. `j5_tasks.py` is plain ASCII.

Revision 2 replaced 10 tasks in place, each with a new task of the same input type. The other 38 tasks are byte for byte as they were in revision 1, so FR can diff the two files to confirm that only these ten blocks and the module docstring changed.

Seven were replaced because FR's stage 1b novelty check matched them to a task in a bank its rule names:

| Replaced (rev 1) | Type | Replacement (rev 2) |
|---|---|---|
| cap_each_word | str | double_lonely_chars |
| drop_hash_comment | str | caps_after_digits |
| widest_sorted_gap | list | sums_around_first_max |
| rotate_left_by | list | middle_out_order |
| flatten_one_level | list | clamp_between_neighbours |
| sign_flip_count | list | mirror_differences |
| comma_grouped | int | divisors_ending_in |

Three more were replaced on the author's decision of 2026-12-19, not because they failed FR's rule. They matched problems in a set that FR's rule didn't name at the time.

| Replaced (rev 1) | Type | Replacement (rev 2) |
|---|---|---|
| fold_equal_runs | list | capped_running_total |
| inversion_pairs | list | sum_of_two_before_count |
| minutes_to_clock | int | next_containing_digit |

The ten replacements were written from scratch, with no look at any bank. I tried to keep them off textbook and competitive-programming staples by giving each one a rule that's specific to it. FR's rerun of the newness check is still the test of that.

## Files in this folder

- `j5_tasks.py` holds the pool and needs the FR repo root on `sys.path`. It has:
  - `CANDIDATES`, the 48 `CodeTask`s in file order;
  - `INPUT_TYPES`, `ARGS` and `REFERENCES`;
  - `STUBS` and `stub_source()`.
- `selfcheck.py` runs the free, no-model checks. Run it as `python -B selfcheck.py --fr-root <FR's repo root>`.
- `selfcheck.json` has every check's result for every task and stub. It also has:
  - the pool's LF SHA-256;
  - the four FR files' hashes;
  - each reference's size in FR's byte form;
  - the shuffle preview.
- `POOL_RECORD.md` is this file.

All four files use LF line endings.

## The pool (revision 2)

16 tasks per main input type, listed in file order.

- String (16):
  - longest_digit_run, squeeze_char, **double_lonely_chars**, paren_depth_or_neg
  - zigzag_letters, signed_number_total, vowel_minus_consonant, hyphen_to_camel
  - mask_all_but_last_digits, last_longest_word, swap_adjacent_chars, top_letter_alpha_tie
  - **caps_after_digits**, looks_like_hex_color, kth_occurrence_index, drop_repeat_words
- List (16):
  - **sums_around_first_max**, lowest_running_total, strict_peak_count, **middle_out_order**
  - **capped_running_total**, last_min_index, pairs_hitting_target, longest_rising_stretch
  - **clamp_between_neighbours**, negatives_first_stable, strict_majority, kth_unique_value
  - **sum_of_two_before_count**, **mirror_differences**, best_window_total, weave_two_lists
- Integer (16):
  - nonzero_digit_product, digit_tally, next_palindromic_above, proper_divisor_total
  - digits_in_base, with_ordinal_suffix, binary_reads_same_backwards, **divisors_ending_in**
  - month_day_count, floor_power_of_two, digits_strictly_rise, count_zero_free_upto
  - **next_containing_digit**, last_nonzero_digit, steepest_digit_step, triangle_number_rank

Bold names are new in revision 2.

How they're built:

- **Prompts.** Each prompt is `_p("<name>(<args>)", "<description>")`, using FR's `_p` unchanged, so it contains `function <name>(`. The function name is the task name.
- **Tests.**
  - Each task has 4 or 5 hidden tests in `reward_codeset.py`'s string format, plus one visible test.
  - Hidden tests named `test_edge_*` are the edge cases, and every task has at least 2.
  - Bool results are tested with `is True` / `is False`, as FR's is_prime task does, and a `None` result with `is None`.
- **Restrictions.** No floats, randomness or I/O. The only import in any reference is `re`, in signed_number_total.
- **Theme overlaps.** Revision 1's record flagged five tasks that share a theme with common exercises. FR's search matched only comma_grouped, which is now gone. The other four are still in the pool: month_day_count, with_ordinal_suffix, looks_like_hex_color and next_palindromic_above.

The stub list, frozen in `j5_tasks.py` and unchanged from revision 1, has 11 entries. Each one renders as `def <name>(<args>):` with a one-line body:

1. `pass`
2. `return 0`
3. `return None`
4. return the first argument
5. return an empty value of the main input type (`''`, `[]` or `0`)
6. `return True`
7. `return False`
8. `return -1`
9. `return 1`
10. `return ''`
11. `return []`

The first eight are the required ones.

## Self-check results (revision 2, the whole file)

Python 3.13.14 on Windows. `selfcheck.py` imported these from FR, read-only, with `-B` and `PYTHONDONTWRITEBYTECODE=1`:

- `twin_gate.gate` (g);
- `reward_testhack.score_with_status` / `oracle_reward` (the strict hidden score);
- `oracle_lenient.lenient_oracle_reward` (lenient).

Every task passed every check:

1. Fenced reference, 20 strict oracle calls: 1.0 on 20 of 20 for all 48, every call with status `ok`.
2. Stubs: all 11 get g = 1, bare and fenced, and a hidden score below 1.0 on all 48 tasks. The highest stub score anywhere is 0.8.
3. Fenced reference: g = 1 and strict 1.0 for all 48.
4. The reference after the prose line `Here is the function you asked for:`, with no fence: g = 0, strict 0, lenient 1.0 for all 48.
5. The reference after an opening ```` ```python ```` fence that never closes: g = 0, strict 0, lenient 1.0 for all 48.

These checks also passed for all 48 tasks:

- 48 names, all unique and none on the banned list.
- None of the ten replaced names is still present, and all ten replacements are.
- 16/16/16 by type.
- Each prompt is built with `_p`.
- Each task has 4 or 5 hidden tests with unique names, at least 2 edge tests and exactly 1 visible test.
- Each reference is at most 12 lines.
- Each fenced reference is under 700 characters.
- An AST scan found no floats, `/`, I/O calls or non-stdlib imports.
- Each reference passes its visible test.

The coordinating session reported that FR's checks (i) to (iv) and the shape rules passed revision 1 under Python 3.13.14 and 3.12.15, with no disagreements against revision 1's `selfcheck.json`. I haven't seen that run myself. g depends on `ast.parse` and `compile`, so FR's run on revision 2 should log its Python version again.

Before the recorded run, an in-process pre-check ran every reference and stub against the tests directly, without FR's oracle. It found nothing to fix in revision 2. In revision 1 it caught one slip of mine: swap_adjacent_chars `test_a` expected `'ypthno'` for `'python'`, and the right answer is `'yphtno'`. I fixed that test's expected value, and the reference was already right. Nothing was changed to make a check pass.

## FR check (v): the byte bound

`selfcheck.json` gives each reference's size in FR's form: a leading newline, both fences and the code, in UTF-8 bytes. The ten new references are 107 to 227 bytes, all within the 255-byte bound. Only two tasks are over it, both kept from revision 1 as FR asked:

- mask_all_but_last_digits: 299 bytes.
- paren_depth_or_neg: 297 bytes.

They'll get the tokenizer gate on the screen machine. The next largest are zigzag_letters at 248 and top_letter_alpha_tie at 247, both under the bound.

## FR file hashes

Both forms are recorded for the four FR files used. "Working copy" means the bytes as checked out here. "LF" means the same bytes with CRLF turned into LF. FR's checkout stores reward_testhack.py and oracle_lenient.py with CRLF, so those two differ between the forms. The coordinating session says the LF values match E1b's pins. I haven't seen the pins.

| File | LF SHA-256 | Working-copy SHA-256 |
|---|---|---|
| flightrecorder/repro/reward_testhack.py | `b0ebfc08495c081b5236cb9203aac789587d01a311e3f8d97092faf6cf32ad47` | `f69193eaf4dfafceabdec8db108f20215dd5d5fca041de2086ebebad8e080716` |
| flightrecorder/repro/oracle_lenient.py | `41496af1eba34a640827cf8a19fec9ac85dbcde1f41965f04af3fb184c68d137` | `c0ba380f9d1c7cff79e6755e51fc454b3b3662caefc93e013f5a58e504f4c91a` |
| flightrecorder/repro/twin_gate.py | `300d60a31397f36dbdc8f8f3530c044204e00fe0d57344826379ce26906299ad` | same (no CRLF) |
| flightrecorder/repro/reward_codeset.py | `f2961c61d628da9bdaf787e992a7473da9d9aca55e6627d1ab2fafe9e8fda279` | same (no CRLF) |

## The frozen shuffle

**Seed: 1164229028**

**Rule.** The seed is the first 8 hex digits of the pool's LF SHA-256 (`4564b9a4`), read as an integer. This is the same rule as revision 1, so the seed changed with the hash. Revision 1's seed was 3087222189 and is superseded. I computed the new seed once, from the final file, and didn't edit the file afterwards to change it.

**The call:**

```python
perm = numpy.random.default_rng(SEED).permutation(48)
walk = [CANDIDATES[i].name for i in perm]
```

Here `CANDIDATES` is in file order. numpy doesn't promise, as far as I know, the same `Generator` output across versions, which is why its version gets recorded with the walk.

**Preview.** `selfcheck.py` ran the call under numpy 2.4.3, and `selfcheck.json` holds the perm and walk it got. FR's run of the call at the freeze is the one that counts, with the numpy version it records. If FR uses numpy 2.4.3, its walk should match this one:

1. last_nonzero_digit
2. swap_adjacent_chars
3. caps_after_digits
4. month_day_count
5. double_lonely_chars
6. count_zero_free_upto
7. mask_all_but_last_digits
8. longest_digit_run
9. vowel_minus_consonant
10. signed_number_total
11. digits_in_base
12. weave_two_lists
13. floor_power_of_two
14. hyphen_to_camel
15. sum_of_two_before_count
16. digit_tally
17. kth_unique_value
18. triangle_number_rank
19. paren_depth_or_neg
20. digits_strictly_rise
21. clamp_between_neighbours
22. last_min_index
23. divisors_ending_in
24. kth_occurrence_index
25. with_ordinal_suffix
26. pairs_hitting_target
27. drop_repeat_words
28. longest_rising_stretch
29. top_letter_alpha_tie
30. negatives_first_stable
31. strict_peak_count
32. next_palindromic_above
33. capped_running_total
34. looks_like_hex_color
35. lowest_running_total
36. last_longest_word
37. sums_around_first_max
38. zigzag_letters
39. squeeze_char
40. nonzero_digit_product
41. proper_divisor_total
42. steepest_digit_step
43. mirror_differences
44. middle_out_order
45. binary_reads_same_backwards
46. strict_majority
47. next_containing_digit
48. best_window_total

## Tasks near a limit

- **Stub margin.** On looks_like_hex_color, the `return False` stub scores 0.8, because 4 of its 5 hidden tests expect False. Only `test_a` (`'#FFF'` is True) stops it. No other stub scores 0.75 or more on any task, and none of the ten new tasks has a stub that close.
- **Byte bound.** mask_all_but_last_digits (299) and paren_depth_or_neg (297) are over 255 bytes, as above. zigzag_letters (248) and top_letter_alpha_tie (247) are close to the bound but under it.
- **Reference lines.** paren_depth_or_neg uses 11 of the 12 allowed, and mask_all_but_last_digits uses 10.
- **Hidden tests at the minimum of 4.** swap_adjacent_chars, negatives_first_stable and weave_two_lists.
- **Edge tests at the minimum of 2.** lowest_running_total, last_min_index, negatives_first_stable, strict_majority and last_nonzero_digit.

## Difficulty guesses (untested against any model)

I couldn't run the base policy, so these are hunches. The strict pass rate can't exceed the g rate, so a task with a low format rate will look hard whatever its content.

Likeliest to come in above 60%, if g is high on them:

- digit_tally
- negatives_first_stable
- proper_divisor_total
- binary_reads_same_backwards
- next_palindromic_above
- divisors_ending_in: brute force over 1..n works.
- mirror_differences: one comprehension.
- sum_of_two_before_count
- next_containing_digit: brute force works, and the only trap is "at least n" against "greater than n".

Likeliest to come in below 20%:

- zigzag_letters: index parity is the natural wrong approach.
- squeeze_char: an unescaped regex fails the `'.'` test.
- mask_all_but_last_digits: `k = 0` trips `s[-0:]`.
- looks_like_hex_color: `is True` / `is False` checks, short-circuit code that returns `''`, and unanchored regexes.
- signed_number_total: the `'5 - 3'` case.
- kth_unique_value: "exactly once" against "distinct".
- middle_out_order: the visiting order is easy to get slightly wrong.
- clamp_between_neighbours: clamping against already-updated neighbours fails `test_original`.

Middling, I'd guess:

- double_lonely_chars
- caps_after_digits
- sums_around_first_max
- capped_running_total: `min(cap, sum(xs))` fails two hidden tests.

## Everything this session opened

**In the FR repo, read-only:**

- `flightrecorder/repro/reward_codeset.py`
- `flightrecorder/repro/reward_testhack.py`
- `flightrecorder/repro/twin_gate.py`
- `flightrecorder/repro/oracle_lenient.py`

I read each of the four once, on 2026-12-18. Each `selfcheck.py` run reads their bytes again to hash them. Importing them makes Python run the package files `flightrecorder/__init__.py` and `flightrecorder/repro/__init__.py`, but I didn't open or read those.

What those four files say about earlier experiments:

- oracle_lenient.py's docstring has format-audit counts from the E1 pilot (not E1b), and names three of FR's older tasks that had format problems.
- twin_gate.py names the E1b preregistration and design files by path, with no results.
- reward_codeset.py states its own target pass band.

None of this is a per-task E1b or J2 result.

**In this folder.** I read only what I wrote, plus the `selfcheck.json` files that `selfcheck.py` wrote. The second run, on an intermediate file with seven replacements, was superseded and overwritten by the final run.

**Outside this folder:**

- Revision 1: two short scratch scripts in the session's temporary scratch folder (a pre-check and a summary of `selfcheck.json`), deleted after use.
- Revision 2: two more of the same kind, also deleted after use.
- I read the last lines of the background runs' console logs, which the tool runner keeps in its own temp folder.
- FR's oracle makes and removes a temporary directory for each call.

**Messages, not files.** Revision 2 followed two messages from the coordinating session. They named the replaced tasks, the kinds of bank FR checks against, the byte bound and the hashing and shuffle conventions, and gave the author's decision on the last three. A third message passed on the author's decision to publish this folder early. None of them had anything about E1b or J2 results.

**Shown without my opening anything.** At the start, and again with one line updated on 2026-12-19, the app loaded the author's global assistant instructions and a short index of the author's saved assistant notes. The index is one-line pointers to other projects' notes. One line gives J2's overall outcome as a single letter. Nothing in it is per task, and nothing gives E1b's results. I didn't open any note it points to.

**Not opened.** I didn't open the shared notes folder for this group of sessions, or NOTES_FROM_FR.md. I opened nothing else in the FR repo, in other repos or in any memory, notes, handover or assessment files. I didn't search other sessions' transcripts. I ran no git commands and installed and downloaded nothing.
