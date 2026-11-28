# G14 — Frozen 2019 model comparison review

**Independent Technical PASS within the aggregate verification scope. Sterling's acceptance is pending.** On the 2019 held-out cohort, matrix factorisation (M2) improved all three observed relevance metrics over popularity (M0) and increased both catalogue coverage and long-tail slot share. Neighbourhood collaborative filtering (M1) reached more films and allocated more slots to the long tail than M0, but scored lower on all three relevance metrics. The result shows that personalisation alone did not ensure higher relevance in this experiment. [Frozen G05 aggregate](G05_Aggregate_Evaluation_Results.json)

## 2019 held-out results

All entries are percentages. The primary metric is macro Recall@10.

| Model | Recall@10 | Precision@10 | Recall@20 | Coverage@10 | Long-tail Slot Share@10 |
|---|---:|---:|---:|---:|---:|
| M0 · Popularity | 2.4682 | 4.1803 | 3.9738 | 0.5993 | 0.0000 |
| M1 · User-based collaborative filtering | 0.6290 | 1.1165 | 1.2154 | 12.1386 | 58.2659 |
| M2 · Bias-aware matrix factorisation | 3.4485 | 5.3700 | 5.8682 | 3.4827 | 32.9862 |

Final fitting uses **23,799,461** ratings before 2019-01-01 00:00 UTC, including the November–December 2018 bridge. Held-out evaluation uses [2019-01-01, 2019-11-01) UTC. Users need at least five fitting ratings and at least one rating in the evaluation window. This gives **4,792 recommendation-eligible users**. Each model ranks all fitting-observed movies the user did not rate during fitting. The shared protocol ranks finite scores first, breaks ties by ascending movie ID, fills missing slots with fitting popularity and takes Top-10 as the prefix of Top-20. Lists are fixed at the cutoff. An eligible positive is a held-out candidate movie with an observed rating of at least 4.0. [G06 protocol](G06_Shared_Recommendation_Evaluation_Protocol.md) · [Final bundle pins (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view)

- **Relevance:** Macro averages weight each of **4,514 positive-eligible users** equally. Precision@10 divides their Top-10 hits by 10. Recall@10 and Recall@20 divide their hits at the corresponding K by their eligible-positive counts. The **278 zero-positive users** still contribute to coverage and exposure. The relevance values, cohort and metric contract were reconciled against the frozen sources. Individual user outcomes were outside this audit.
- **Coverage:** Recalculated from the original distinct recommendation counts over **52,057 fitting-observed movies**. M0 had **312**, M1 **6,319**, and M2 **1,813** distinct Top-10 movies. Coverage measures catalogue reach aggregated across users. Within-list diversity would require a separate definition and analysis.
- **Long-tail slot share:** Recalculated from **0**, **27,921**, and **15,807** Top-10 tail slots for M0, M1, and M2 over **47,920 slots** per model. The tail is outside the smallest fitting-popularity prefix covering at least 80% of fitting interactions. The frozen partition contains 2,262 head and 49,795 tail films. Slot share measures exposure under that definition. It does not measure fairness, consumption, or whether a recommendation was seen in actual use. [G05 aggregate](G05_Aggregate_Evaluation_Results.json) · [G05 report, Table 2 (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view)

## Paired relevance differences versus M0

The point changes below were calculated independently from full-precision aggregate values. Each percentage-point difference subtracts M0's score from the model's score. Relative change divides the difference by the corresponding M0 score. Intervals are the frozen paired **95%** intervals in percentage points. Values are rounded only for display.

| Comparison | Metric | M0 (%) | Model (%) | Difference (pp) | Relative change | Frozen 95% CI (pp) | Verification |
|---|---|---:|---:|---:|---:|---|---|
| M1 vs M0 | Recall@10 | 2.4682 | 0.6290 | −1.8392 | −74.51% | [−2.1355, −1.5508] | Direct change, historical CI |
| M1 vs M0 | Precision@10 | 4.1803 | 1.1165 | −3.0638 | −73.29% | [−3.3541, −2.7713] | Direct change, historical CI |
| M1 vs M0 | Recall@20 | 3.9738 | 1.2154 | −2.7584 | −69.41% | [−3.1413, −2.3759] | Direct change, historical CI |
| M2 vs M0 | Recall@10 | 2.4682 | 3.4485 | +0.9803 | +39.72% | [+0.6083, +1.3367] | Direct change, historical CI |
| M2 vs M0 | Precision@10 | 4.1803 | 5.3700 | +1.1896 | +28.46% | [+0.8728, +1.4931] | Direct change, historical CI |
| M2 vs M0 | Recall@20 | 3.9738 | 5.8682 | +1.8944 | +47.67% | [+1.4401, +2.3470] | Direct change, historical CI |

For each row, the two point estimates come from the frozen G05 aggregate, the changes from G14 arithmetic, and the CI from the frozen aggregate and G05 Table 3. G14 checked all six printed interval pairs against the full-precision frozen endpoints. The archived evaluator uses **2,000** paired resamples of the positive-eligible user differences with replacement, seed **20261123**, and the 2.5th and 97.5th percentiles. The recorded seed, number of draws, unit and convention agree with the freeze and aggregate metadata. G05 Stage 5 QA records reproduction of all six intervals using per-user evidence. G14 did not inspect that evidence or draw bootstrap samples. These intervals describe uncertainty conditional on the fitted models and observed evaluation cohort. They do not propagate model-refitting, validation-selection, temporal drift or external-population sampling uncertainty. [G05 report, Table 3 (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) · [Stage 5 QA (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) · [Archived evaluator (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view)

| Comparison | Coverage change (pp) | Coverage relative change | Long-tail slot share change (pp) | Long-tail relative change |
|---|---:|---:|---:|---|
| M1 vs M0 | +11.5393 | +1,925.32% | +58.2659 | Undefined, M0 = 0 |
| M2 vs M0 | +2.8834 | +481.09% | +32.9862 | Undefined, M0 = 0 |

The coverage and exposure changes are descriptive. The large relative coverage changes reflect M0's small denominator for relative change, a baseline coverage rate of 0.5993%. No interval is reported for coverage or long-tail exposure in this review.

### Interpretation for the group report

M2 shows the strongest observed balance between relevance and exposure among the evaluated configurations. It retrieves a higher fraction of the cohort's recorded positives than popularity and broadens the set of movies receiving recommendation slots. M1 reaches more of the catalogue and allocates a higher fraction of slots to the long tail than either alternative, but gives up observed relevance relative to M0. This establishes a trade-off for this protocol and cohort. It does not identify why either method behaved as it did or imply that the same trade-off holds for other users or periods.

The chronological experiment concerns returning users with fitting history and candidate movies already represented in fitting. User preferences are only partially observed. An unobserved rating does not establish dislike, and offline held-out relevance does not identify a causal effect on satisfaction or engagement. Exposure is measured from offline recommendation slots. The report should avoid extrapolating to cold-start users or unseen-catalogue items.

## 2018 validation as model-selection context

These are the results of the fixed baseline and selected configurations on [2018-01-01, 2018-11-01) UTC, with fitting before 2018-01-01. Values are percentages.

| Model | Recall@10 | Precision@10 | Recall@20 | Coverage@10 | Long-tail Slot Share@10 |
|---|---:|---:|---:|---:|---:|
| M0 · Popularity | 2.2855 | 4.0464 | 3.5963 | 0.6811 | 0.0037 |
| M1 · User-based collaborative filtering | 0.5332 | 1.0415 | 1.1326 | 14.0635 | 56.3995 |
| M2 · Bias-aware matrix factorisation | 3.7006 | 5.5826 | 6.1236 | 3.8270 | 31.4939 |

Validation used **5,175** positive-eligible users for relevance, **45,074** fitting movies for coverage, and **54,020** slots from **5,402** eligible users for exposure. G14 matched all 15 displayed values to the frozen validation summaries and appendix and reconciled M0 with the G09 independent result. These metrics describe selection-window results. Cohorts and fitting catalogues differ across the two windows. Do not interpret their differences as a controlled estimate of temporal drift. [Technical appendix, A1](G05_Evaluation_Technical_Appendix.html) · [G09 validation benchmark](G09_Validation_Benchmark.json) · [G13 selection review](G13_M2_Tuning_and_Diagnostics_Review.md)

## M01–M03 evidence matrix

| Scope | Directly verified in G14 | Reconciled against historical evidence | Unverified or outside scope |
|---|---|---|---|
| **M01 · Comparison and population** | 15 displayed 2019 values and 15 selected 2018 values agree with the respective public tables. All six coverage/long-tail ratios recomputed from supplied integer counts. Counts, windows and recorded candidate contract reconcile. | Common cohort, unseen fitting-observed candidates, stable lists and original numerator counts derive from the G05 bundle, protocol and output metadata. | Original user-level outcomes, recommendation rows and count regeneration. |
| **M02 · Freeze and chronology** | Both freeze copies match, all seven frozen production source files and four archived Stage 4 scripts match byte pins, and recorded validation completion precedes the recorded freeze. Reviewed ordering of fitting, checkpoint verification and label use in source. | Fitting-bundle and recommendation manifest references tie to the freeze. Existing G05/G12/G13 evidence records the applicable model settings, controls and scope. | Independent first-ever access to 2019 labels, and live hash checks of restricted data or recommendation payloads. No leakage is demonstrated by that evidence gap. |
| **M03 · Differences and diagnostics** | Recalculated six absolute and six relative relevance differences. Checked all six frozen CI pairs against G05 Table 3 to publication precision. Reconciled timing scope, finite score counts and fallback metadata with the appendix. | Stage 5 lists prior reproduction of the intervals from frozen per-user data. Runtime, memory, numerical traces and checkpoint verification remain historical. | Independent macro outcome or bootstrap reconstruction, production-scale rerun and convergence. No new test or tuning decisions. |

M0 ranks by fitting popularity. M1 uses 20 neighbours, shrinkage zero and minimum overlap two. M2 uses rank 16, penalty 10 and ten ALS sweeps with fitting seed `20261122`. The chronology in the recorded workflow is **validation completion → configuration freeze → final fitting and fixed scoring → committed recommendation checkpoints → held-out evaluation**. The recovery journal ends at `2026-11-23T01:24:10.640234Z`, followed by the freeze recorded at `01:47:10.115487Z`. The archived evaluator validates committed recommendations before it opens permitted positives. Both the final screening of eligible windows and the absence of earlier out-of-workflow access are separate from the evaluation command's order. No independent first-access log was available in the evidence under review. [Frozen configuration](G05_Frozen_Model_Configuration.json) · [Recovery journal (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) · [Stage 4 commands (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) · [Evaluator (reviewer ZIP)](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) · [G12 implementation verification](G12_Matrix_Factorisation_Verification.md)

The Stage 4 appendix records **100% finite candidate scores** for M0 and M2 and **4.1126%** for M1, from 10,152,813 of 246,870,318 positions. All three filled Top-10 and Top-20 with zero fallback users and slots. M1's limited catalogue-wide finite support does not imply any user received a short list in the recorded run. Combined fitting/scoring elapsed seconds and sampled peak RSS were **17.35 s / 422.1 MiB** for M0, **336.62 s / 681.1 MiB** for M1, and **291.70 s / 733.2 MiB** for M2. These are historical measurements on the recorded environment. The ten-sweep objective check supports numerical execution. Convergence remains unestablished. [Technical appendix, A2](G05_Evaluation_Technical_Appendix.html) · [G13 diagnostics](G13_M2_Tuning_and_Diagnostics_Review.md)

## Provenance and reviewer replay

Download the [approved reviewer ZIP](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view) and extract it to a fresh directory.
The ZIP contains 30 files and has SHA-256 `28216908d64ec53b40e673b92864fa8d371122439286f0b3bb4710cee4152342`. Its `reports/G14_QA.log` contains the original command, full-precision output and permitted source hashes. Start PowerShell in the extracted root containing `README.md`, with Python 3.13 available as `python`. Run the checksum check and the unchanged aggregate audit body from the QA log:

```powershell
Get-Content -LiteralPath SHA256SUMS | ForEach-Object {
    $pin, $file = $_ -split '  ', 2
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $pin) {
        throw "SHA-256 mismatch for $file"
    }
}
```

```powershell
$log = Get-Content -Raw -Encoding UTF8 -LiteralPath reports/G14_QA.log
$match = [regex]::Match($log, "(?s)EXACT POWERSHELL REPLAY COMMAND\r?\n@'\r?\n(.*?)\r?\n'@ \|")
if (-not $match.Success) { throw "Original QA command was not found" }
$match.Groups[1].Value | python -I -X utf8 -B -
if ($LASTEXITCODE -ne 0) { throw "G14 verification exited with code $LASTEXITCODE" }
```

No MovieLens data, extra Python packages or repository checkout are needed. The Windows package replay completed both PowerShell blocks with exit 0. The independent reviewer reported 29/29 indexed checksums and exit 0 on Linux by running the standard-library Python body from the QA log. That review reproduced aggregate arithmetic and the published-interval reconciliation. Per-user outcomes and bootstrap draws were outside its scope.

| Key file | SHA-256 |
|---|---|
| `movielens-25m-statistical-learning/docs/G05_Aggregate_Evaluation_Results.json` | `214685240055a9577c5dff91775d241cf4f87f371898dec71eb9c568de7a5938` |
| `movielens-25m-statistical-learning/docs/G05_Frozen_Model_Configuration.json` and `reports/g05_independent/stage4/frozen_models.json` | `c946b0fa10023ffd512589f521193a0b703dcbb609790a4ee265ca3af6027f35` |
| `reports/g05_independent/stage5/G05_report.html` | `b8815c930a6e85a801d49ecd0cfc6301ff19f72189178792dffb81c4b78c18ec` |
| `reports/g05_independent/stage5/qa_checklist.json` | `a728ee53e86eadd336dcfd433aa38de635efa7658260c57f40461cc9d212b298` |
| `reports/g05_independent/stage4/recommendations/recommendations_manifest.json` | `6f469ef272f83bf0f47101578736a3bf1d64ce846ddb39a811d023e669167f24` |

**Handover status.** Independent Technical PASS within aggregate scope. Sterling's dated acceptance and any outstanding upstream sign-offs remain pending. The archived QA reports their checks separately from historical claims about restricted payloads. [G14 task in Notion](https://app.notion.com/p/41a232a28ded819984affd878fd9f81c) · [Reviewer ZIP](https://drive.google.com/file/d/1033SyFAuiy5ECAuyaCZEBVcyWa6Bbx6L/view)
