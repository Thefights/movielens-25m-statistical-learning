# G06 — Shared Recommendation and Evaluation Protocol

**Status:** Conditionally accepted at independent review. Targeted refinements verified and awaiting final reviewer acceptance.  
**Implementation choice:** Option A. Reuse the current production code. Add contract documentation, regression tests, and the recorded psutil dependency. No model, metric, cutoff or result changes.

## Stage A · Scope and evidence

The approved question compares relevance, catalogue coverage and long-tail exposure against popularity. The 2026 course handbook sections 11–17 require a transparent baseline, at least two justified methods, evaluation aligned with intended use, diagnosis and reproducibility. The team handbook records Python (decision O02). A standalone original rubric PDF, independently authenticated proposal, and exact Notion WBS wording were unavailable to this audit. The matrix therefore uses the supplied G06 requirements as the planning reference. It does not infer missing WBS entries or claim that the course mandated the exact G05 design. [Course handbook](https://docs.google.com/document/d/1UXI1AuEB3PNzBd0F3E5jS5jmW4bUSkBC/edit) · [Team handbook](https://docs.google.com/document/d/1sroo-aO3PLjA0URmMlEUt140dLWOgOnP/edit)

The repository contains G03 build, configuration and verifier code under analysis/preprocessing/, the G04 EDA notebook and reusable functions, and the seven G05 modules under analysis/g05_recommender_evaluation/. The local evidence workspace contains reviews/G02_Audit/audit_summary.md, reports/G03_validation.json, reports/g04_independent/E06/E06_validation.json, and reports/g05_independent/. G02 reports timestamp ties affecting 78,496 users and unique rating pairs. G03 records byte-identical compressed repeats and raw canonical equivalence. G04 records the same 25,000,095-row canonical ratings digest. The protected G03 manifest was not opened. G05 protocol reconciliation used the Stage 1 manifest snapshot and membership verification, Stage 2 plan, Stage 3 verifier log, Stage 4 freeze, aggregate pins and recommendation **manifest only**, Stage 5 report and QA, reviewer guide and aggregate preview. Historically restricted runners were inspected as text. No row-level test data, individual recommendation lists or private per-user result files were opened.

In the table, repo module names refer to analysis/g05_recommender_evaluation/. Workspace evidence paths are relative to the parent workspace. Bounded synthetic verification is separate from historical full-data verification.

| Requirement or issue | Why it matters | Original Notion requirement | Implementation | Evidence and code location | Verification | Gap or risk | Action | Frozen G05 impact |
|---|---|---|---|---|---|---|---|---|
| Common UTC cutoffs and same-second events | A model cannot train on another user's future history | Not available | Global timestamp partition, half-open windows | partitions.py:45; reports/g05_independent/stage1/membership_verification.json | Synthetic boundaries and historical full membership check | A per-user split would estimate a different question | KEEP | None |
| Static lists and bridge | Makes validation and test reflect fixed-cutoff recommendation | Not available | Refit includes all pre-2019 interactions, including bridge. Test and post-test are outside fitting | reports/g05_independent/stage4/prepare_final.py:20 and score_final.py:106 | Code and aggregate reconciliation | No updating or rolling deployment evaluation | KEEP | None |
| Returning cohort and future activity | Future window activity is unknown at deployment | Not available | Retrospective window activity selects evaluation users. Fitting counts and histories drive scores | partitions.py:85; validation_runner.py:44; Stage 4 score_final.py:106 | Code, counts and synthetic label-free scoring | Scoring only cohort IDs reveals the evaluation slice to orchestration. No full pre-cutoff serving-population estimate | KEEP and disclose | None |
| Zero positives and cold start | Cohort and denominator choices affect conclusions | Not available | Zero-positive users contribute to exposure. Warm short-history users and cold users are excluded. Fitting-unobserved positives are excluded | evaluation.py:45,66; reports/g05_independent/G05_phase2_window_support.json | Synthetic and aggregate reconciliation | Results concern returning eligible users and fitting-observed movies | KEEP | None |
| Common exhaustive universe | Equal candidate opportunity across models | Not available | Sorted fitting catalogue minus seen set, no negative sampling | evaluation.py:5,10; validation_runner.py:44 | Synthetic and historical aggregate positions | Helper assumes unique ordered keys. Validate at input boundary | KEEP | None |
| Nonfinite scores and fallback | Sparse support can coexist with complete lists | Not available | Complete ordered batches, NaN/±Inf removed, score ties by ascending movie ID, shared fitting-popularity fill | evaluation.py:10; scoring_gate.py:141 | Synthetic ties, fallback, duplicates and batch invariance | Direct sparse input must be expanded to aligned batches. No evidence of fallback on final test | ALREADY SATISFIED | None |
| Short or malformed lists | Silent denominator changes would bias comparisons | Not available | Reject fewer than K candidates, duplicates or invalid scores keys. Require full unique Top 20 for relevance | evaluation.py:10,45 | Synthetic rejection | Existing APIs use known positive K. Any new arbitrary-K front end needs validation | KEEP | None |
| Relevance and macro weighting | Users with many labels must not dominate | Not available | Rating ≥4.0; intersect positives with candidates; per-user recall and fixed-slot precision; macro on positive users | evaluation.py:45,59,66 | Threshold, intersection, perfect/partial/zero and macro fixtures | Unobserved items remain unknown | KEEP | None |
| Coverage and popularity head | Exposure needs a consistent fitting-only universe | Not available | Coverage uses union over all eligible users divided by fitting catalogue. Tail is complement of minimal ≥80% interaction prefix | evaluation.py:73,103 | Synthetic boundary and tie; historical head counts reconciled | Aggregate coverage does not quantify within-list diversity | KEEP | None |
| Paired uncertainty and relative changes | Pairing avoids comparing different user populations | Not available | Same user keys and relevance flag. User-level bootstrap, 2,000 draws, percentile; undefined relative change stored as null when baseline zero in Stage 4 | evaluation.py:89; reports/g05_independent/stage4/evaluate_final.py:14 | Synthetic cohort check; aggregate arithmetic checked. Prior Stage 5 independently reproduced intervals | Zero-baseline branch inspected only. Conditional intervals exclude refitting variability | KEEP | None |
| Model specification and freeze | Avoid selection after test access | Not available | Frozen JSON and validation grid. Benchmark SVD is a feasibility model, while research M2 is observed-only ALS | docs/G05_Frozen_Model_Configuration.json; validation_runner.py:15,84; explicit_als.py:42; scoring_gate.py:121 | Freeze bytes verified, grid size and model IDs checked, historical selection independently verified | Stage 1 timing is not production ALS evidence | KEEP | None |
| Separate generation and scoring | Final labels must not influence ranks | Not available | Stage 4 fitting-only runner commits lists before evaluator opens positives. Shared validation orchestration loads approved validation labels for evaluation | reports/g05_independent/stage4/score_final.py:106 and evaluate_final.py:14; option_c_preflight.py:49 | Static inspection, synthetic scorer check, manifest and previous QA | Option C is procedural and affords no OS-level enforcement | KEEP | None |
| Reproducibility and portability | Future code should use the right entry point | Not available | Repo package was renamed after G05. Archived custodial scripts keep historical imports. psutil is used by resource instrumentation | Reports archived under stage3_option_c/ and stage4/; scoring_gate.py:42; requirements.txt | Current imports and tests executed | Historical commands require an authorized historical layout. Full rerun outside scope | REVISE dependency and document archive mapping | None |
| Separate new framework or duplicated metric implementation | Divergent metrics can invalidate comparisons | Not applicable | Shared evaluation.py already serves all families; benchmark and final orchestration intentionally differ | evaluation.py; validation_runner.py:44; archived score_final.py and evaluate_final.py | Code inspection | User bootstrap is currently orchestration-level, not a public API | REMOVE proposed duplication | None |
| Changes to threshold, sample universe, dynamic lists, holdout regime or cohort | Changes the estimand after test observation | Not applicable | No change authorized | Freeze, protocol and prior QA | Approval gate | A competing design would require a prospectively frozen protocol and independent test evidence | BLOCKED / NEEDS APPROVAL | None applied |

No result-changing defect was identified in the inspected contract and aggregate evidence. This conclusion is bounded by evidence access. It is not an independent rerun of G05.

## Stage B · Shared contract for G07

1. **Fitting context.** Fix a UTC cutoff and verified data/configuration identifiers. Use only earlier fitting interactions, sorted observed movie IDs, each user's seen history, fitting movie counts and the deterministic head/tail split. Store fitting interactions sparsely. Retrospective window activity is an evaluator/cohort field. Scorers accept user histories and fitting artifacts without reading held-out ratings, positives, or future popularity.
2. **Candidates.** Use evaluation.candidates with sorted unique catalogue and seen keys in the same key space. Compute fitting catalogue minus fitting-seen movies. When operating on CSR indices, translate to movie IDs before ranking and tie-breaking. The evaluator requires K=20 available to serve a complete Top-20 list. If fewer are available or the set is empty, fail with a diagnostic. A future short-list policy needs approval.
3. **Scoring.** M0 uses counts; M1 uses binary cosine with minimum overlap 2 and mean-centred deviations; M2 uses bias-aware observed-only ALS. Provide ordered candidate IDs and numeric scores as contiguous batches. Score magnitudes have meaning only within a model/user ranking. Dense per-user vectors and sparse score maps are both compatible by mapping missing scores to NaN in small candidate-aligned batches. A sparse map cannot omit candidates from the ranking input. Nonfinite scores mean unavailable rather than negative preference. Provenance identifies the family, frozen settings, fitting input and code.
4. **Ranking.** Use evaluation.rank, requiring each candidate exactly once in order. Sort finite scores descending, break ties by ascending movie ID, then append as-yet-unselected eligible movies in fitting popularity order. Invalid, repeated, missing or misordered keys and unfillable lists fail. A lack of finite support is expected for some models and must be diagnosed. Use one Top-20 list, with Top-10 its prefix.
5. **Recommendation evidence.** Reuse the existing per-model checkpoint and parent manifest schema. Model/setting and fit manifest are at checkpoint level. User-keyed lists contain movie IDs in implicit rank order, candidate and finite counts, and history band. Score retention is optional. With finite-first ranking, fallback is a suffix starting after min(finite count, K). Pin committed output and keep rows in authorized storage. No extra schema or storage format is needed.
6. **Evaluator.** Verify provenance, matching user/cohort and catalogue identifiers, exact candidates, ranking completeness and the test manifest before using authorized positives. Filter held-out positives to candidate IDs and rating ≥4.0. For P the eligible-positive set, compute Recall@K = hits/|P| and Precision@10 = hits/10. Return None when |P| is zero and omit those users from all three relevance means. Reject an entirely undefined relevance cohort. Exposure uses every eligible user. Coverage is distinct Top-10 films divided by fitting catalogue size. Tail share is tail slots divided by ten times all eligible users. Compute paired differences against M0 for matching user keys and availability. Resample users with replacement, using 2,000 draws, seed 20261123 and the 2.5th/97.5th percentiles. Report percentage points and relative change separately. Relative change at zero baseline is undefined.
7. **Configuration ownership.** docs/G05_Frozen_Model_Configuration.json is the public freeze for model identities, fitting seed 20261122, bootstrap settings and test cutoffs. The verified Stage 1 partition and Stage 3 configuration are archived controls for their stages. evaluation.py is the source for shared metric semantics. This document describes them without introducing another executable config. Proposed extensions require an explicit method decision before evaluation.

Offline relevance describes observed positives. Missing ratings do not establish dislike. Recommendation slots do not establish consumption, coverage does not establish list diversity, and long-tail allocation does not establish fairness. The confidence intervals condition on fitted models and the observed cohort. Decreasing ALS objective values establish numerical checks during the fixed sweeps, while convergence remains unestablished.

### Executable G07 example

Run from the repository root with the project Python environment. The inputs below are entirely synthetic. Import the shared functions from `analysis.g05_recommender_evaluation.evaluation`. Build the recommendation lists before passing held-out ratings into the evaluator.

```python
import numpy as np
from analysis.g05_recommender_evaluation.evaluation import (
    candidates, catalogue_popularity, exposure_metrics, macro_metrics,
    observed_positive_movies, rank, relevance_metrics,
)

# Fitting-only inputs. Interaction columns are zero-based catalogue positions.
catalogue = np.arange(1, 23)
fitting_columns = np.repeat(np.arange(22), [9, 9] + [1] * 20)
seen = {1: np.array([1, 2]), 2: np.array([3, 4])}
popularity, tail = catalogue_popularity(fitting_columns, catalogue)

# A model returns one finite score per user in this sparse-support example.
supported = {1: 4, 2: 22}
unseen, top20 = {}, {}
for user in seen:
    keys = candidates(catalogue, seen[user])
    scores = np.where(keys == supported[user], 1.0, np.nan)
    top20[user], finite = rank(keys, [(keys, scores)], popularity, k=20)
    assert finite == 1
    assert top20[user][0] == supported[user]  # The remaining slots use fallback.
    unseen[user] = keys
top10 = {user: movies[:10] for user, movies in top20.items()}

# Evaluation-only inputs. Movie 99 is outside the fitting catalogue.
held_out = {1: {3: 4.0}, 2: {5: 3.5, 99: 5.0}}
per_user = {
    user: relevance_metrics(top20[user], unseen[user], observed_positive_movies(ratings))
    for user, ratings in held_out.items()
}
assert per_user[2] is None
assert macro_metrics(per_user) == dict(recall_at_10=1.0, precision_at_10=0.1, recall_at_20=1.0)
exposure = exposure_metrics(list(top10.values()), catalogue, tail, k=10)
assert exposure["coverage"] == 13 / 22
assert exposure["tail_slot_share"] == 1 / 20  # User 2 supplies the single tail slot.
```

- `catalogue_popularity(indices, movie_ids)` takes fitting interaction columns and a strictly increasing catalogue with a positive fitting count for every movie. It returns two arrays, the full popularity order and its tail subset.
- `candidates(catalogue, seen)` takes sorted unique arrays in the same movie-ID space and returns a sorted NumPy array of unseen keys. `rank(keys, batches, popularity, k=20)` takes those keys and ordered pairs of aligned key and score arrays. Each candidate must appear exactly once. It returns a list of movie IDs and an integer finite-score count. Use NaN for missing scores. Supply at least 20 candidates and a fitting-popularity order that can fill the list.
- `observed_positive_movies(ratings_by_movie)` returns a set from a movie-ID-to-rating mapping. `relevance_metrics(top20, keys, positives)` intersects it with the candidates and returns a per-user metric dictionary or `None`. `macro_metrics(per_user)` averages defined rows and fails if there are none.
- `exposure_metrics(rankings, catalogue, tail, k=10)` returns coverage and tail counts and shares. Supply the lists from **all** eligible users, including those with undefined relevance. Each Top-10 prefix must have ten unique catalogue IDs.

## Stages C–D · Implementation and verification

Option A suffices. There are no changes to production functions. The dependency pin matches G05's recorded psutil version and was already installed in the project environment. Run from the shared repository root with the existing workspace environment:

```powershell
& ../.venv/Scripts/python.exe -B -m unittest discover -s test -p test_g06_evaluation_protocol.py -v
```

| Executed test | Expected and observed |
|---|---|
| Global boundaries and identical seconds | Exact boundaries map to the next interval. Users sharing a timestamp receive the same code. Only fitting values are parsed by the Stage 1 scanner. PASS |
| Candidate and relevance threshold | Exclude seen/unobserved movies. 3.5 fails, 4.0 and 4.5 qualify, NaN fails and zero eligible positives yield None. PASS |
| Shared candidates and fallback | Equal scores use ascending IDs. Invalid nonfinite scores fall through to deterministic popularity. Batch layouts produce identical results. Top 10 is the prefix. PASS |
| Invalid keys and short lists | Empty or short candidates, duplicate, invalid or misordered scored keys and malformed lists fail. PASS |
| Macro, precise denominators and hit cases | Perfect, partial and zero hits checked. Precision denominator is 10. Macro differs from micro. Entirely undefined population fails. PASS |
| Coverage and 80% head | Repeated recommendations count once for coverage, tail slots count each occurrence, exact 80% and popularity ties are handled. PASS |
| Pairing | Reject differing cohorts or relevance availability. Preserve signed difference for valid users. PASS |
| Manifest integrity | A wrong pin fails after file allowlist and config checks. With a matching pin, an incorrect cutoff fails at bundle scope and a missing file fails at the allowlist. PASS |
| Frozen configuration and aggregate arithmetic | Freeze SHA-256, model settings, grid sizes, slots, fallback totals and signed/relative values reconciled. PASS |
| Fitting-only scoring | Synthetic M1 and M2 use fitting ratings only. M1 missing support is NaN. Repeat ALS factors and traces match with the same seed. PASS |
| Integrated zero-positive cohort | The user with no eligible positives is excluded from macro relevance. Their recommendations increase aggregate coverage to 13/22 and contribute the only tail slot across 20 slots. PASS |

The relative-change formula is verified for nonzero baselines using published metrics. The Stage 4 evaluator constructs `relative_percent` as `100 * mean_difference / baseline` when baseline is nonzero and `None` otherwise. This guard was inspected in the historical evaluator. Executing that historical branch was out of scope, and no new production helper was added. The published M0 tail share of zero must be described in percentage points or slot counts if comparing it to another model.

## Stage E · Aggregate reconciliation

| Measure | Validation | Held-out test |
|---|---:|---:|
| Fitting ratings | 22,488,700 | 23,799,461 |
| Window ratings | 1,052,013 | 1,134,170 |
| Eligible users | 5,402 | 4,792 |
| Positive-eligible users | 5,175 | 4,514 |
| Zero-positive users | 227 | 278 |
| Eligible positive pairs | 105,506 | 91,759 |
| Fitting catalogue | 45,074 | 52,057 |
| Candidate positions | 240,819,837 | 246,870,318 |
| Top-10 exposure slots | 54,020 | 47,920 |
| Head / tail movies | 2,192 / 42,882 | 2,262 / 49,795 |
| Head interactions | 17,991,299 | 19,040,220 |

Stage 1's disjoint counts, including 258,748 bridge and 66,464 post-test rows, sum to 25,000,095. Phase 2 threshold-five diagnostics support the cohort and catalogue counts. Final recommendation manifest and public aggregate agree on catalogue, head and tail. The final head covers at least 80%; minimality was checked synthetically and in prior Stage 4 evidence, since aggregate counts alone cannot prove it. M1 finite-score support was 4.1126% in final testing. All three final models recorded zero fallback users and slots at K=10 and K=20. Stage 5 QA already reproduced all six final paired intervals. G06 verified aggregate arithmetic without opening restricted per-user inputs or repeating the resampling.

### Decision record and handover

| Status | Decision |
|---|---|
| Frozen G05 | Preserve the cutoffs, models and seeds, retrospective eligibility rules, fitting-only candidates, fixed Top-20 lists, metric denominators, and paired bootstrap. The historical counts are evidence assertions in tests only. |
| Verified by G06 | Reuse the existing shared functions under Option A. Synthetic cases verify ranking, failure behavior, cohort denominators, and fit-only scoring. Public aggregate arithmetic and historical counts reconcile. This is verification evidence. |
| Team and reviewer decisions on record | Team handbook O02 records Python. The project accepted Stage 4 and supplied the frozen configurations. The independent reviewer conditionally accepted G06's methodology and Option A. Final G06 acceptance is pending. |
| Future decisions | Any change to eligibility, cutoffs, short-list behavior, outcome, or candidate rules needs prospective review. Do not infer approval for a portable replay runner or for accessing restricted evidence. |

Use the shared functions and the G05 freeze in G07. The original Notion WBS was created before EDA; revise its checklist when data, tests, or verified implementation evidence justify changes. The exact WBS wording was unavailable in this audit.
