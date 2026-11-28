# G13 — Frozen M2 tuning and diagnostics review

**Independent Technical PASS within the aggregate evidence scope. Sterling's acceptance is pending.** The reviewer reproduced the aggregate checks from a fresh extraction of the 32-file archive. The independent reconciliation confirms rank 16 and regularisation penalty 10 as the winner under the frozen 2018 validation rule. Complete validation objective traces and independent first access to 2019 labels remain unverified. Those limits do not prevent review of the available evidence. [G13 requirements](https://app.notion.com/p/41a232a28ded81378dbce3a040ee49d0)

## S05 — Validation grid and selection

The approved grid was rank \(\{8,16,24\}\) crossed with penalty \(\{1,10\}\). Models were fitted before 2018-01-01 UTC and scored for the validation window [2018-01-01, 2018-11-01) UTC. The common candidate pool comprised fitting-observed movies unseen by the user in fitting. The historical runner used one validation bundle and shared candidate and ranking functions across all six M2 configurations. Relevance was macro averaged over **5,175 positive-eligible users**, with relevance defined by an eligible observed rating of at least 4.0. Catalogue coverage used **45,074 fitting-observed movies**. Long-tail slot share used **54,020 Top-10 slots from 5,402 eligible users**. Unobserved relevance was unknown. [Stage 3 report (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [G06 contract](https://github.com/Thefights/movielens-25m-statistical-learning/blob/6a817e47c3c11744a568ccfec83ea6d281705744/docs/G06_Shared_Recommendation_Evaluation_Protocol.md)

All entries below are percentages. The ranking and gap use the unrounded values. The verifier independently checked all 30 displayed metric cells against the frozen aggregate.

| Place | Rank | λ | Recall@10 | Precision@10 | Recall@20 | Coverage@10 | Long-tail slot share@10 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | **16** | **10** | **3.7006** | **5.5826** | **6.1236** | **3.8270** | **31.4939** |
| 2 | 24 | 10 | 3.6538 | 5.3546 | 5.9023 | 4.0822 | 25.4813 |
| 3 | 8 | 10 | 3.4998 | 5.0647 | 5.5303 | 3.0461 | 41.7975 |
| 4 | 16 | 1 | 1.1933 | 1.6329 | 1.9208 | 8.0778 | 90.5831 |
| 5 | 24 | 1 | 1.1317 | 1.6406 | 2.0047 | 10.5072 | 87.1214 |
| 6 | 8 | 1 | 0.8344 | 1.1382 | 1.4629 | 4.0245 | 94.8445 |

The prespecified rule maximised validation macro Recall@10. Configurations within `1e-12` on the proportion scale of the best value tie for selection, with smaller rank first, then larger penalty. The observed gap between rank 16/penalty 10 and rank 24/penalty 10 was **0.0468044024 percentage points**. The tie set contained one configuration. Its settings and recorded metrics exactly match the freeze. Rank 24/penalty 10 recorded higher catalogue coverage, which was a separate outcome. The selection establishes a winner on this validation window under the frozen rule. It does not establish statistical superiority, global hyperparameter optimality or an unbiased post-selection estimate. No new significance test was performed. [Config (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Selection code](../analysis/g05_recommender_evaluation/validation_runner.py#L84) · [Aggregate](../docs/G05_Aggregate_Evaluation_Results.json)

G09 independently reconciled the popularity baseline for this same validation window. This review reuses that baseline evidence for context. The 2019 frozen M2 results are reported separately by G05. This review uses the held-out aggregate metadata to reconcile score availability. Final-test model comparisons belong to G14. [G09 report](https://github.com/Thefights/movielens-25m-statistical-learning/blob/b4d2c0c/docs/G09_Metrics_and_Baseline_Benchmark.md) · [G05 technical appendix](https://drive.google.com/file/d/1Q8TVDSTyNgVUWzvob0_7w42NeCvqfnR4/view)

## S05–S08 evidence matrix

| Scope | Directly verified in G13 | Historically reconciled | Not yet verified |
|---|---|---|---|
| S05 Selection | Six settings; exact ranking and runner tie rule; 30 displayed metrics; selected row and freeze match. | One approved validation bundle and common cohort/metric definitions. | Raw per-user metric recomputation and independent timestamp of first label access. |
| S06 Diagnostics | Read the fixed ten-sweep loop and numerical guard; inspected recovery validator; compared six displayed finite/fallback rows with their published conventions; reconciled final score totals across aggregate and metadata. | Stage 3 reports objective endpoints and zero fallback for all six. Historical verifier reported accepting 13 checkpoints. Stage 5 QA records 21 finite, decreasing objective readings for final M2. | All objective values for the six Stage 3 runs and the final run at the half-sweep level. |
| S07 Freeze and interfaces | Seven production and four Stage 4 script hashes match recorded pins. Source shows fitting-only scoring and G06 candidates, seen exclusion, deterministic Top-K and fallback. | Manifest references the frozen configuration, code and fitting inputs. G12 independently verified the mathematical and Top-K behaviour on synthetic fixtures. | Historical fitting-bundle and per-user recommendation payload integrity was not independently replayed here. |
| S08 Resource and recovery | Verified historical journal references and counted 13 starts, 13 completions and zero skips in the recovery run. Independently calculated journal elapsed times. | Historical checkpoints were verified. Original M0 and first M1 were rerun to recover missing per-user evidence. Resource measurements are historical. | Full recovery replay, timing anomaly cause, and general scalability. |

## Numerical evidence and access boundary

The frozen ALS implementation records one initial objective and two block-update values per sweep, for 21 values across ten complete sweeps. The objective check requires finite values and permits increases only within `1e-10 * max(1, abs(previous))`. The Stage 3 recovery validator applies these conditions to checkpoint history. Its historical verifier reported completion across 13 configurations. The public Stage 3 report and aggregate provide endpoint and metric evidence. They contain no complete set of the six actual tuning traces. The Stage 2 `option_c_als.json` provides a separate rank-24, penalty-1 preflight trace, which is a different recorded run. No authorised aggregate-only export of the six Stage 3 traces was located in the checked local evidence or team Drive. [Frozen ALS](../analysis/g05_recommender_evaluation/explicit_als.py) · [Recovery validator (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Historical verifier output (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view)

For an independent half-sweep check, the custodian need only release **one aggregate record per M2 configuration**, with rank, penalty, fitting seed, checkpoint SHA-256 as a provenance reference, sweep count and the 21 ordered objective values. Include identifiers for Stage 3 and its config. The same compact record for the final fit is useful if authorised. Retain all original inputs and omit user IDs, per-user metrics, recommendation lists and rating payloads. Check the length, finiteness, logged endpoints and successive tolerance on that export. A newly executed trace check is pending this evidence. The six reports already document 100% finite scores and zero fallback users and slots at K=10 and K=20. The final aggregate directly reconciles to **246,870,318 / 246,870,318 finite positions** and zero fallback users and slots at both K values. These are score-availability diagnostics. [Stage 3 report (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [G05 aggregate](../docs/G05_Aggregate_Evaluation_Results.json)

Final M2 historically recorded an initial regularised fitting objective of **26,796,677.92** and a final objective of **12,613,210.25** after ten sweeps. Stage 5 QA reports 21 finite values and a decrease at every half-sweep. The fixed iteration count and declining objective support the recorded numerical execution. They do not establish convergence or global optimality. The ALS objective measures fit to observed ratings, whereas Recall@10 measures the ranking of eligible held-out positives. Neither the objective nor finite score coverage establishes recommendation quality. [Technical appendix](https://github.com/Thefights/movielens-25m-statistical-learning/blob/6a817e47c3c11744a568ccfec83ea6d281705744/docs/G05_Evaluation_Technical_Appendix.html) · [Stage 5 historical QA (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view)

## Chronology, recovery and resource scope

| Event | UTC | Evidence |
|---|---|---|
| Validation recovery finished | 2026-11-23 01:24:10.640234 | Journal event. Its result digest reference agrees with the freeze and public aggregate. |
| Configuration froze | 2026-11-23 01:47:10.115487 | Same timestamp in the byte-identical repository and Stage 4 frozen configuration. |
| Recommendation manifest written, local indication | 2026-11-23 02:01:30.8203906 | Local filesystem last-write metadata for the manifest. |
| Final evaluation result written, local indication | 2026-11-23 02:02:55.7917923 | Local filesystem last-write metadata only. The result payload was not read. |

The recorded execution sequence supports the intended validation-before-test workflow. Source review confirms the custodian preparation checks the freeze before preparing final positives, and the final evaluator checks saved recommendations before opening permitted positives. No independent first-access log was located in the sources reviewed. First access to 2019 labels could not be independently established. No leakage is demonstrated by this evidence gap, and procedural compliance is not fully independently proven. If a separate custodian log exists, request only the earliest authorised access timestamp in UTC, the process or role, and the input identifier. Local modification times do not establish first access. [Archived preparation (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Archived evaluator (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view)

The original journal records completion of M0 and M1 ranker settings 20 neighbours and shrinkage 0, then a start without completion for the next configuration. The recovery journal has 13 starts and completions with zero skips, including M0 and that first M1. The wrapper reconciles recovered aggregates with original results when present. Its separate historical verifier checked committed hashes, cohorts, summaries, selected settings and intervals from the checkpoints. This review checked journal provenance, counts and source code. It did not replay checkpoints or bootstrap. Historical recovery tests recorded seven passes. G12's 16-test replay and the existing G06 and G09 evidence cover their prior scopes; they were not rerun for this aggregate review. [Original journal (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Recovery journal (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Verifier (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Recovery test log (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [G12 report](https://github.com/Thefights/movielens-25m-statistical-learning/blob/6a817e47c3c11744a568ccfec83ea6d281705744/docs/G12_Matrix_Factorisation_Verification.md)

| Run | Reported duration | Sampled peak RSS | Measurement scope |
|---|---:|---:|---|
| Stage 3 selected M2 | 466.56 s | 533.5 MiB | Fitting, scoring and per-user validation evaluation inside the measured block |
| Stage 4 final M2 | 291.70 s | 733.2 MiB | Fitting and recommendation scoring. Held-out evaluation ran separately. |
| Stage 3 rank 16, penalty 1 | 25,382.24 s | 511.4 MiB | Anomalous historical measurement. The journal start-to-completion span is 25,376.942115 s. |

Neither selected-run figure provides standalone fitting time. The anomaly is excluded from comparative speed claims. Its cause is unresolved. The runtimes do not establish scalability or cross-platform performance. The recorded environment used Python 3.13.2, NumPy 2.5.5, SciPy 1.18.1 and psutil 7.2.2. [Measurement code](../analysis/g05_recommender_evaluation/scoring_gate.py#L42) · [Stage 3 report (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view) · [Stage 4 scorer (reviewer ZIP)](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view)

## Canonical Handbook

The canonical copy visible in the team's shared **Z_GroupProject → Document** folder is **MovieLens 25M – Project Master Handbook & AI Context.docx**, Drive ID `1sroo-aO3PLjA0URmMlEUt140dLWOgOnP`, with Drive modification time `2026-11-25T14:20:11.315Z`. The document identifies itself as canonical. No alternate canonical copy was located in the accessible search. D3 and D11 describe the adopted ALS. **D3.1 still ends with the obsolete statement that no MF variant is selected in this same canonical copy.** Label the earlier alternatives as proposal history and replace the closing statement after review with the following wording:

> G05 selected bias-aware explicit matrix factorisation fitted to observed ratings using alternating least squares (ALS). The frozen M2 uses rank 16, regularisation penalty λ = 10, fitting seed 20261122 and ten complete sweeps. The same fixed penalty applies to user biases, item biases and latent factors without scaling by observation counts. Truncated SVD was used in the Stage 1 feasibility assessment. See D11, the frozen G05 configuration and the G12 verification report for implementation and reproducibility evidence. The ten-sweep policy does not establish convergence.

No Handbook content was edited. [Canonical Team Handbook, D3.1](https://docs.google.com/document/d/1sroo-aO3PLjA0URmMlEUt140dLWOgOnP/edit) · [Frozen G05 configuration](https://github.com/Thefights/movielens-25m-statistical-learning/blob/6a817e47c3c11744a568ccfec83ea6d281705744/docs/G05_Frozen_Model_Configuration.json) · [G12 verification report](https://github.com/Thefights/movielens-25m-statistical-learning/blob/6a817e47c3c11744a568ccfec83ea6d281705744/docs/G12_Matrix_Factorisation_Verification.md)

## Reviewer replay and proposed package

Download and extract the [G13 reviewer ZIP](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view). Its README provides a self-contained standard-library replay with Python 3.13. To use the identical verifier published here, run the command below from the repository root and replace the sample path with the extracted ZIP directory. The verifier reads the approved inputs in that directory. Its allowlist names the published aggregates, pinned code, freeze, journals and permitted manifests. It hashes bytes before parsing and never opens checkpoint payloads. [Verifier](../tests/verify_g13_aggregate.py) · [Actual QA log and full digest inventory](https://drive.google.com/file/d/1E-eYyUzzFlsXy0mcFAqUzLs4wdLHpApg/view)

```powershell
python -I -B tests/verify_g13_aggregate.py "<extracted-G13-evidence-root>"
```

The successful Stage B run exited 0 in **0.168 s** on Python 3.13.2. The initial run hit a UTF-8 BOM in the archived command JSON. The verifier now accepts that encoding, and the underlying source bytes were preserved. The QA log records both executions. The independent reviewer reported 31/31 indexed checksums matching and exit code 0.

| Key reference | SHA-256 |
|---|---|
| G05 aggregate | `214685240055a9577c5dff91775d241cf4f87f371898dec71eb9c568de7a5938` |
| Repository and Stage 4 model freeze | `c946b0fa10023ffd512589f521193a0b703dcbb609790a4ee265ca3af6027f35` |
| Stage 3 recovery journal | `4702745ee902c6d13b2a2bdaa9f8605fe5aed24fe4062c5585e03d5b638c58d0` |
| Stage 4 recommendation manifest | `6f469ef272f83bf0f47101578736a3bf1d64ce846ddb39a811d023e669167f24` |

The local reviewer ZIP contains the three Stage B files, a README, a SHA-256 index, the package replay log and the permitted inputs. G06, G09 and G12 remain linked references for their existing tests and evidence. A custodian-approved trace export or first-access metadata can be provided separately if it becomes available. The ZIP excludes the Stage 3 validation results JSON containing paired-user data, private checkpoints, fitting bundles, recommendation rows and 2019 labels.

**Review gate.** The aggregate ranking, frozen selection and integrity checks are ready for Sterling. Record the two independent evidence gaps and the proposed D3.1 correction separately from the technical verdict.
