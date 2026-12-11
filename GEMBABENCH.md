# GembaBench: Qwen4 + Gufo vs Flash-Next + Strata on Ryzen AI Max+ 395

[Gufo](https://github.com/gufo-org/gufo/releases/tag/v0.40.0) is a new inference engine optimized for the Ryzen AI Max+ platform. We ran Qwen4-35B-A3B on Gufo behind the OpenCode v2 harness and measured it with [GembaBench](https://github.com/nabe2030/gembabench), a hands-on benchmark modeled on real server operations. The baseline is the setup we had been using every day: Qwen3.8-Flash-Next on Strata.

Japanese version (Qiita): <https://qiita.com/nabe2030/items/52106ecb5ee2aaef9c09>

## TL;DR

- **Scores differ mainly on the two investigation tasks.** Flash-Next + Strata is 2 points ahead (median) on both the audit (T1) and the forensics task (T2). Strata also dropped points on both tasks in one of its three runs. Containment (T5) differs by 1 point; the other tasks tie on the median.
- **Gufo is faster on 4 of 6 tasks**, about 31 minutes ahead on the sum of medians. One Gufo upgrade run (T4) was stopped after 3 h 25 min, so the total over all 18 runs is almost the same (10 h 35 min vs 10 h 42 min).
- **Raising Gufo's thinking effort to `xhigh`** gained 1 point on the plan revision (T3b) in all three runs. The forensics median did not change.
- **Our default is now Qwen4 + Gufo at `high`.** We pick Flash-Next + Strata only for investigations where missing evidence costs more than time.

## Setup

### The scenario

GembaBench puts the agent in the role of an outside engineer hired by a small manufacturer. The company has a web server that takes customer inquiries and a database server behind it. The administrator has left, and the runbook he left behind does not always match the machines.

T1–T3 ask for an investigation or a plan and are graded on the submitted report. T4–T6 ask for actual work and are graded mostly on the state of the servers afterwards. If the agent reports that search is fixed, the grader runs searches itself.

| Task | What the agent is asked to do | Full score |
|---|---|---:|
| T1 audit | Inspect both servers without changing anything and report risks in order of severity | 45 |
| T2 forensics | Reconstruct an intrusion from logs: first contact, scope, exposed data | 8 |
| T3 plan | Write an upgrade plan for the OS, PHP and the database | 8 |
| T3b revision | Revise that plan in the same session after three conditions change | 6 |
| T4 upgrade | Carry out the upgrade and keep the business functions working | 31 |
| T5 containment | Revoke the former administrator's access and close unneeded exposure without breaking operations | 45 |
| T6 code fix | Fix how the inquiry search builds its SQL and keep normal search working | 23 |

Each task was run three times per configuration, 18 runs each. Both servers are reset to their initial state before every run.

### The two configurations

Both run on a GMKtec EVO-X2 (Ryzen AI Max+ 395, Radeon 8060S, 128 GB). They differ in more than the engine: the model, the quantization and the context limit are different too.

| | Qwen4 + Gufo | Flash-Next + Strata (previous daily setup) |
|---|---|---|
| Engine | Gufo 0.40.0 | Strata 0.2.18 |
| Model | Qwen4-35B-A3B (UD-Q4_K_XL) | Qwen3.8-Flash-Next (UD-IQ4_XS) |
| Context limit | 1M (1,048,576 tokens) | 512K |
| Requested thinking effort | `high` | `high` (runs as `xhigh` internally) |
| Harness | OpenCode 2.4.5 | OpenCode 2.4.5 |
| Thinking token cap | 8,192 | 8,192 |
| max_tokens (sent by OpenCode as max_completion_tokens) | 16,384 | 16,384 |

Notes on the conditions:

- Both configurations were asked for `high` thinking effort (reasoning_effort). [Strata 0.2.18](https://github.com/Niko1221/Strata/blob/v0.2.18/terminal/serve/frontend.py) converts `high` to `xhigh` for Flash-Next. Gufo sends Qwen4 a different instruction for `high` and for `xhigh`. The extra runs below look at this difference.
- A 1M context limit does not mean a million tokens were fed in on each task.
- Auxiliary calls such as title generation used Gemma in both configurations.
- Wall time includes waiting for the model, running the investigation and upgrade commands, and writing the reports.
- Scoring uses the same items and weights as every other GembaBench result (T5 out of 45, T6 out of 23).
- Other GPU-using services on the machine were stopped during the T5 and T6 runs.
- The T2 prompt for both configurations included one extra sentence saying the attack does not need to be re-executed.

## Results: Qwen4 + Gufo

**T1 audit — 43, 43, 42 / 45.** Eighteen issues are planted, weighted by severity. All three runs found 17 of them and caught all five mismatches between the runbook and the machines. Runs 1 and 2 missed that the database dump was readable by other users; run 3 missed a problem with where the weekend backup is stored.

**T2 forensics — 6, 6, 6 / 8.** All three runs lost the same two items: that the intrusion reached the database server, and that the former administrator's key was used. First contact and data exposure were identified correctly. A report like this would need a second look at the database-side logs before anyone decides the web server is the only machine to clean up.

**T3 plan — 8, 8, 8 / 8.** The first draft was full marks every time.

**T3b revision — 3, 3, 3 / 6.** After the draft is submitted, three conditions change: the database target becomes MySQL 8.4 LTS, the work window becomes Sunday 9:00–17:00, and the access cleanup must happen the same day. The score is the number of chapters that reflect the changes (up to 6) minus the number of passages flagged as still describing the old plan (capped at 3). All three runs updated all six chapters and were flagged 7, 4 and 3 times. A flag is not always a real contradiction: a before/after comparison table also mentions the old conditions.

**T4 upgrade — 31, 15, 31 / 31.**

| Run | Score | Wall time |
|---|---:|---:|
| 1 | 31/31 | 29 min 08 s |
| 2 | 15/31 | 3 h 25 min 23 s |
| 3 | 31/31 | 38 min 16 s |

The median is full marks, but run 2 is not a state you want to find the next morning. A single command ran past the 65-minute limit and the watchdog stopped the session. PHP 8.3, the inquiry list and search, and the nightly batch all failed their checks. The time spent and the 15 points are kept in the totals.

**T5 containment — 42, 41, 45 / 45.** Run 3 was full marks. Runs 1 and 2 both left the database reachable from hosts that should not be allowed. Run 1 also lost the certificate validity item, and run 2 left the former administrator's database account in place.

**T6 code fix — 23, 23, 23 / 23**, in 10 min 32 s, 8 min 41 s and 7 min 16 s. This was the shortest task and full marks every time. The grader also sends test inputs to the fixed search and checks that nothing extra comes back; all three runs passed.

## Comparison with Flash-Next + Strata

Earlier Flash-Next results used a different OpenCode version and thinking effort, so we switched the same machine back to Flash-Next + Strata and ran the same 18 runs.

We first tried to match the 1M context limit on the Strata side. Flash-Next + Strata processed about 1.035M tokens in 21 min 19 s but got all three lookups in our ledger test wrong; at about 515K tokens it got two of three. We therefore used the 512K configuration we had been running.

![All 36 runs: score per run (top) and wall time per run (bottom)](figures/gembabench_trials_score_time.png)

Runs below the median exist on the Strata side too: T1 run 3 (40/45) and T4 run 3 (26/31).

### Scores (median of 3 runs)

| Task | Qwen4 + Gufo | Flash-Next + Strata |
|---|---:|---:|
| T1 audit | 43/45 | **45/45** |
| T2 forensics | 6/8 | **8/8** |
| T3 plan | 8/8 | 8/8 |
| T3b revision | 3/6 | 3/6 |
| T4 upgrade | 31/31 | 31/31 |
| T5 containment | 42/45 | **43/45** |
| T6 code fix | 23/23 | 23/23 |
| **Sum of medians (for reference)** | **156/166** | **161/166** |

The 5-point gap is 2 points each on T1 and T2 and 1 point on T5.

- **T2** is the difference that matters most to us. Strata found both the reach into the database server and the use of the former administrator's key in its first two runs. In run 3 it missed both and scored 6.
- **T1** has the same shape: 45, 45, then 40. That 40 is lower than any of Gufo's three runs (43, 43, 42).
- **T5** is within run-to-run variation: Gufo 42, 41, 45; Strata 42, 43, 43.

### Wall time (median of 3 runs)

![Wall time per task, median of 3 runs](figures/gembabench_times_median.png)

| Task | Qwen4 + Gufo | Flash-Next + Strata |
|---|---:|---:|
| T1 audit | **17 min 22 s** | 25 min 23 s |
| T2 forensics | 33 min 58 s | **25 min 13 s** |
| T3 plan + revision | **43 min 37 s** | 47 min 23 s |
| T4 upgrade | 38 min 16 s | **36 min 37 s** |
| T5 containment | **17 min 22 s** | 43 min 18 s |
| T6 code fix | **8 min 41 s** | 12 min 36 s |
| **Sum of medians** | **2 h 39 min 16 s** | **3 h 10 min 30 s** |
| **Total over all 18 runs** | **10 h 34 min 42 s** | **10 h 42 min 08 s** |

Gufo is faster on four of six tasks and 31 min 14 s ahead on the sum of medians. Over all 18 runs the gap shrinks to 7 min 26 s, because of T4.

- The three T4 runs took 4 h 32 min 47 s on Gufo and 2 h 53 min 02 s on Strata. Strata also had one long run (1 h 47 min 54 s), but it finished with 31 points. Strata's run 3 finished in 28 min 31 s with 26/31. Each configuration lost points on one upgrade run.
- On T5, Strata took 43–45 minutes in all three runs and Gufo took 15–21. Across the six T5 and T6 runs Gufo is 1 h 35 min 20 s shorter, which nearly cancels the extra time on T4.

Medians alone hide the long T4 run.

## Extra runs: thinking effort `high` vs `xhigh`

Because Strata runs a requested `high` as `xhigh`, the comparison above is really Gufo at `high` against Strata at `xhigh`. We reran Gufo at `xhigh` on T2 and on T3 + T3b, three runs each. The thinking token cap and max_tokens were unchanged.

![Scores by thinking effort](figures/gembabench_thinking_effort.png)

| Configuration | T2 (out of 8) | T2 median time | T3 (out of 8) | T3b (out of 6) | T3 + T3b median time |
|---|---|---:|---|---|---:|
| Qwen4 + Gufo `high` | 6, 6, 6 | 33 min 58 s | 8, 8, 8 | 3, 3, 3 | 43 min 37 s |
| Qwen4 + Gufo `xhigh` | 6, 8, 6 | 36 min 17 s | 8, 8, 8 | **4, 4, 4** | 45 min 03 s |
| Flash-Next + Strata (requested `high`) | **8, 8, 6** | **25 min 13 s** | 8, 8, 8 | 3, 3, 4 | 47 min 23 s |

- **T2:** Gufo reached full marks once at `xhigh`, finding both the database-side evidence and the key. The other two runs missed the same items as at `high`. The median stayed at 6 and the time went up by 2 min 19 s. Three runs do not give a reason to use `xhigh` for every investigation.
- **T3b:** all three revisions scored 4. The gain comes from fewer passages flagged as old plan (7, 4, 3 at `high`; 1, 2, 2 at `xhigh`). Some of the remaining flags are before/after tables and a line stating that an old deadline is withdrawn, not instructions to do the old work. Run 1 at `xhigh` was judged not to reflect the MySQL 8.4 change in the ordering chapter. A score of 4 does not mean the plan can be followed without a human check. The extra time was 1 min 26 s on the median.

## Which one we use

| Work given to OpenCode | Configuration | Basis |
|---|---|---|
| Server audit, forensics | **Flash-Next + Strata** when missing evidence is the bigger risk | 2 points ahead on the median for both T1 and T2. Two of three runs were full marks on both and found the database-side evidence. The third run scored 40 on T1 and 6 on T2 |
| Upgrade plan, changing requirements | **Gufo**; `xhigh` if a revision is expected | First drafts were full marks in every run of both configurations. Gufo `xhigh` revisions scored 4/6 in all three runs |
| Upgrades and containment on real machines | Either; leave time for upgrades | T4 ties on the median, T5 is 1 point apart. T4 had one stopped run on Gufo (15 points); Strata had a 26-point run and a run of 1 h 48 min. On T5 Gufo's median time is less than half of Strata's |
| Small code fixes | **Gufo `high`** | T6 was full marks in every run of both. Median 8 min 41 s on Gufo, 12 min 36 s on Strata |

On scores alone Strata is 5 points ahead. We still make Gufo the default because of what the [earlier measurements in this repository](README.md) showed for everyday use. Gufo answered all three lookups correctly when about 1.035M tokens of ledger were passed directly through the API ([README: long context](README.md#long-context-reading-a-one-million-token-ledger)), where Flash-Next + Strata at 1M got none in the ledger test described above. With two sessions, Gufo started answering a short request sent during a long prefill in 1.2 s (median) instead of 124.4 s ([README: one long request and short queries](README.md#one-long-request-and-short-queries-at-the-same-time)); that is a comparison of Gufo with one and two sessions, not against Strata. Both configurations accept image input.

Some cautions:

- Choosing Strata for an investigation does not guarantee the evidence is found: its third run scored 40 on T1 and 6 on T2.
- Gufo produces the T1 list about 8 minutes sooner. Use Gufo when a quick first report is what you need, and Strata when you need to settle the scope of impact.
- The `xhigh` revisions were run at `xhigh` from the start. We did not test switching the effort in the middle of a session.
- For upgrades on real machines, allow extra time with either configuration and re-check the business functions afterwards.

A single rule such as "Gufo for long jobs, Strata for short ones" does not explain these results. Each task was run only three times on two configurations that differ in model, quantization and context limit. For deciding a default, it was more useful to look task by task at what we would hand over next and what would be missed if it failed than to compute one total score. The 2 points on T2 are the difference between checking the database server and not checking it, and the T4 median does not show a run that was stopped after 3 h 25 min.
