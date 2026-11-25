# G09 Metrics and Baseline Benchmark

**Technical verification PASS. Sterling’s reviewer acceptance is pending.** G09 reproduced only the frozen M0 benchmark on the approved 2018 validation bundle. It reused the G05/G06 evaluation functions, checked every ordered list against a separate exact sort, and recalculated all five metrics independently. There was no M1/M2 refitting or tuning and no 2019 test access.

## Protocol and three-way reconciliation

Fit before 1 January 2018 UTC. Validate in [1 January 2018, 1 November 2018) UTC. Include users with at least five fitting ratings and one window interaction. Each model ranks all fitting-observed movies except that user's fitting-seen films. Finite scores go first, ties use ascending movie ID, and remaining slots use fitting popularity. Top-10 is the prefix of Top-20. M0 counts all fitting interactions, so it is a transparent common benchmark. Its order is common while its seen filter is user-specific.

An eligible positive is a candidate film with an observed window rating ≥4.0. Recall divides Top-K hits by the user's eligible positive count. Precision@10 divides hits by ten. All three relevance metrics give equal weight to 5,175 positive-eligible users. Coverage divides distinct recommended films by the 45,074 fitting movies. Tail share divides tail slots by the 54,020 Top-10 slots across all 5,402 eligible users. The head is the shortest descending-count prefix reaching 80% of fitting interactions, with ascending movie ID breaking count ties.

| Metric | Frozen G05 | Shared production | Independent reference | Reproduced % |
|---|---:|---:|---:|---:|
| Macro Recall@10 | 0.022854579943280828 | 0.022854579943280828 | 0.022854579943280828 | 2.2855% |
| Macro Precision@10 | 0.040463768115942038 | 0.040463768115942038 | 0.040463768115942031 | 4.0464% |
| Macro Recall@20 | 0.035962621187268777 | 0.035962621187268777 | 0.035962621187268777 | 3.5963% |
| Coverage@10 | 0.0068110218751386608 | 0.0068110218751386608 | 0.0068110218751386608 | 0.6811% |
| Long-tail Slot Share@10 | 3.7023324694557571e-05 | 3.7023324694557571e-05 | 3.7023324694557571e-05 | 0.0037% |

The predetermined tolerance was 1e-12 absolute on [0,1], with zero relative tolerance. The maximum discrepancy against G05 was 6.94e-18. Per-user checks passed for bounds, Recall@20 ≥ Recall@10 and exact reference agreement. The verified counts are 22,488,700 fitting ratings, 105,506 eligible positive pairs, 227 zero-positive users, 240,819,837 candidate positions and 108,040 Top-20 slots. There were 307 distinct Top-10 films, including two distinct tail movies in two slots. The head contains 2,192 films and 17,991,299 fitting interactions. The tail contains 42,882 films.

## Independent checks and G08 provenance

Fitting counts agreed between a bincount and independent indexed accumulation. A Python sort on negative count and movie ID, filtered by each user's fitting history, matched all 5,402 Top-20 lists exactly. Reference relevance uses explicit hit indicators and arithmetic. Coverage uses a set union and tail exposure counts individual slots. These calculations do not use production metric calls.

G08 and G09 used the same user order and ranking serialization: ascending user IDs, movie IDs in rank order, one newline followed by comma-separated IDs in ASCII per user. The resulting digests match. A separate commitment includes user IDs and ordered list contents for the G09 fitting-to-evaluation handoff. G08 reports a differing validation-runner hash, but its verifier uses the pinned shared ranking module directly. G09 checked all seven current module hashes, including the validation runner, against the frozen G05 record. The archived G08 input digest refers to canonical G03 ratings, and G09 uses the independently pinned 2018 Option C bundle derived from that source.

| WBS item | Evidence and status |
|---|---|
| B03 | Shared Precision/Recall reused. G06 fixtures cover perfect, partial and zero hits, relevance threshold, candidate intersection, fixed K, macro versus micro and the prefix rule. G09 checked held-out validation metrics independently. PASS |
| B04 | G06 verifies repeated slots, zero-positive exposure, exact 80% and deterministic popularity ties. G09 derives actual head and tail and verifies coverage and slot counts. PASS |
| B05 | ARP check and exploratory estimate complete. Inclusion as a supplementary diagnostic awaits Sterling. |
| B06 | Repository discovery repaired. All assertions and expected values retained. Invalid, duplicate, incomplete and out-of-catalogue lists are covered. Both path layouts passed 12 tests with zero failed or skipped. |
| B07 | All five metrics, cohort counts and ordered ranks reconcile on the pinned validation bundle. PASS |
| B08 | Frozen settings and shared interface preserved. Use the generated JSON for comparisons after reviewer acceptance. |

## Exploratory diagnostics

**ARP@10 = 51,266.52 fitting interactions per recommendation slot.** The fitting counts sum to 2,769,417,648 over 54,020 slots, with repeated recommendations counted by slot. A two-list fixture gives 20 over four slots, or five. The **unweighted fitting-catalogue mean is 498.93 interactions per film**. It is descriptive and does not account for user-specific exclusions or represent an evaluated random recommender. Raw ARP is sensitive to fitting-period interaction volume.

| Fitting history | Eligible | Positive-eligible | Zero positives | Positive pairs | Mean positives¹ | Median positives¹ | Mean candidates² | Recall@10 | Precision@10 | Recall@20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5–19 | 131 | 130 | 1 | 3919 | 30.15 | 11.50 | 45059.63 | 4.9952% | 10.0000% | 9.2602% |
| 20–99 | 929 | 902 | 27 | 18397 | 20.40 | 9.00 | 45016.02 | 3.0412% | 5.3326% | 4.9893% |
| 100+ | 4342 | 4143 | 199 | 83190 | 20.08 | 10.00 | 44471.94 | 2.0359% | 3.5795% | 3.1153% |

¹ Positive-eligible users only, also the relevance denominator. Empty positive-eligible groups would have undefined relevance. ² All eligible users in the band. Subgroup totals reconcile to the overall cohort. Weighting subgroup relevance means by positive-eligible users reconstructs all three macro means within 1e-12. The smallest band has 130 users in its relevance denominator. Positive-set sizes, candidate availability and cohort composition differ. A Recall difference does not establish that one group is better served. M1/M2 exploratory comparisons were outside this run.

Unobserved ratings have unknown relevance. Aggregate coverage does not measure within-list diversity. Tail exposure and ARP measure allocation of slots, and do not establish fairness or satisfaction. Statistical precision does not establish practical value. Validation and final-test results represent different cohorts and catalogues.

## Reproduction and reviewer handover

Windows Python 3.13.2, NumPy 2.5.5, SciPy 1.18.1, psutil 7.2.2. End-to-end runtime 44.51 s. Ranking and reference comparison took 18.89 s and reached 489.3 MiB sampled RSS. See the JSON for UTC times and source, configuration, module and payload hashes. The benchmark exited 0.

The shared evaluation code is under [analysis/g05_recommender_evaluation](../analysis/g05_recommender_evaluation). The [frozen G05 configuration](G05_Frozen_Model_Configuration.json) and [G09 benchmark JSON](G09_Validation_Benchmark.json) record model choices, metrics and input and code hashes.

For independent replay, use the [G09 reviewer package on the team Drive](https://drive.google.com/file/d/1WcxfJhkkKfeAzyYEYvXDnUpCW8wo1RTi/view). It has the exact test commands, both test outputs, source and verifier. Extract it as a workspace and use the Python and library versions above. The custodian supplies the approved validation bundle via an explicit path. Choose a fresh destination for the replay output.

Option C controls the procedure while OS-level access remains possible. Ranking reads only validated fitting inputs and commits a temporary ranking file by atomic rename and SHA-256 before the evaluator opens the positive payload. The evaluator verifies readback against that commitment. The package does not distribute the temporary ranking file.

| Artifact | SHA-256 |
|---|---|
| Generated benchmark | f49c82f9d928e2730aaeb57d74e945a70be0ce747522d67720de13469b0b1c8b |
| Validation bundle manifest | b376fa6ec5183c16c9e54796e70e9b267112cc6e4ce04c56688ee50eea7b2cec |
| Frozen validation config | cd968fb2fb9ed9693580dec249577e0ce6568846d2d85f4fc9a02de5c6a0b3d5 |
| Public G05 aggregate | 214685240055a9577c5dff91775d241cf4f87f371898dec71eb9c568de7a5938 |
| G08-comparable Top-20 order | 41a97b583b58600f1fe10cfa492d6d8dd510660434b1e09149ca751b74cd35f2 |
| G09 verifier | e89a695d551b64fe1fab02f7490bbd4685d14e3df8279bcec9439284f7f993f8 |

Reviewer acceptance checklist:

- Confirm three-way reconciliation, exact ordered-list matches and ranking encoding.
- Confirm that relevance, coverage and tail exposure use their own denominators.
- Decide whether the exploratory ARP evidence satisfies B05. Preserve the official five metrics and frozen model choices.
- Use only approved validation data for any replay. Record reviewer acceptance before changing status.

The detailed test and verification files are in the linked reviewer package. This repository provides the aggregate benchmark, the method description and the AI-use record. No production functions or frozen G05 results changed.
