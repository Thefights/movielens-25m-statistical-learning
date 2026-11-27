# G12 Matrix Factorisation Verification

**Technical verification PASS. Sterling's reviewer acceptance is pending.** G12 verified the frozen G05 M2 implementation with two synthetic fixtures and reconciled the historical evidence. [G12 reviewer evidence on Drive](https://drive.google.com/drive/folders/1939rBxG6cIo5ZbRD3IXbGvEsGTe2OPs-)

## Mathematical specification

For user \(u\) and movie \(i\), the prediction is \(\hat r_{ui}=\mu+b_u+c_i+p_u^Tq_i\). The mean \(\mu\) is computed once over observed fitting ratings. The objective sums squared residuals over those ratings and adds \(\lambda\) times the sum of squared user and item biases and latent factors. Missing ratings contribute no squared-error terms.

Each block solves \((X^TX+\lambda I)\theta=X^Ty\). For a user update, \(X\) contains an intercept and factors for the movies that user rated. The target subtracts the fixed mean and the opposite item bias. The item update exchanges the roles of users and items. The same \(\lambda\) applies to every bias and factor coordinate and is independent of the block's observation count.

The frozen configuration uses rank 16, penalty 10, fitting seed `20261122`, and ten complete sweeps. The solver checks the initial objective and each of 20 half-sweep updates for finite values and increases beyond its numerical tolerance. [Frozen configuration](G05_Frozen_Model_Configuration.json) · [Production ALS](../analysis/g05_recommender_evaluation/explicit_als.py)

## S01–S04 evidence

| Requirement | Directly verified | Reconciled against historical evidence | Unverified in G12 |
|---|---|---|---|
| S01 Algorithm and rationale | Source matches the frozen explicit observed-rating ALS specification. Independent scalar objective and augmented least-squares checks pass for both blocks. The fixture distinguishes fixed and count-scaled penalties. | Stage 1 used truncated SVD as a feasibility benchmark. G05 evaluated observed-rating ALS. | Comparative performance of ALS and SVD under a matched protocol. |
| S02 Sparse inputs and ID mapping | Source inspection traced fitting-only CSR, the sorted catalogue and CSR transpose. Synthetic fixtures check loss on observed entries and score–ID alignment with non-contiguous IDs. | Stage 4 aggregate and metadata agree on 23,799,461 fitting ratings, 52,057 fitting-observed movies, 4,792 eligible users and 246,870,318 candidate positions. | Historical rating values, membership and ID mappings at row level. |
| S03 Numerical execution and feasibility | Both independent block solves and first-order residual checks pass. Reviewer-package regressions cover seeded repeatability, 21 objective readings and rejection of invalid objectives. | Stage 4 recorded 291.70 s for fitting plus scoring, 733.2 MiB sampled peak RSS, and objective 26,796,677.92 to 12,613,210.25. | A new full-data timing, convergence, global optimality or cross-platform bitwise reproducibility. |
| S04 Scoring and Top-K | The production validation scoring path and shared ranker return the expected Top-10 and Top-20, exclude the highest-scoring seen film, resolve a movie-ID tie and reject misordered keys. | Stage 4 records 246,870,318 of 246,870,318 finite candidate scores and zero fallback users and slots at K=10 and K=20. | Replay of the archived Stage 4 scorer and independent tally of individual historical lists. |

Historical results are documented in the [G05 technical appendix](G05_Evaluation_Technical_Appendix.html) and [aggregate results](G05_Aggregate_Evaluation_Results.json).

## Synthetic fixtures and results

The mathematical fixture is a 3 × 4 CSR matrix with six ratings. User degrees are `(3, 2, 1)` and item degrees are `(3, 1, 1, 1)`. Fixed rank-2 parameters have nonzero biases and factors. A scalar reference computes the loss over the six observed pairs. The block reference uses augmented least squares with the opposite block fixed. The comparisons use `rtol=1e-10` and `atol=1e-12`. The first-order residual infinity norm is bounded by `1e-10 * max(1, ||X.T @ y||_inf)`.

| Check | Result |
|---|---:|
| Objective, independent and production | 105.151041666667 in both calculations |
| Counterfactual objective with zero-filled entries | 170.085937500000 |
| Maximum block coefficient error, user / item | 6.939e-17 / 1.388e-16 |
| Maximum first-order residual, user / item | 2.220e-16 / 2.220e-16 |
| Smallest coefficient gap from count-scaled reference, user / item | 9.570e-02 / 5.341e-02 |

The ranking fixture canonicalises a permuted catalogue of 22 synthetic films, then injects fixed parameters at the production validation runner's fitting boundary. All scores match their independently specified movie IDs. Seen movie 997 scores 36 and is excluded. Movies 110 and 121 tie at 9 and are ordered by ascending ID. Top-20 contains IDs `11, 22, …, 220`; its Top-10 prefix ends at `110`. The test also checks that unordered candidate keys and unordered score batches are rejected. The historical Stage 4 command was inspected separately and was outside the synthetic execution scope.

## Reproduce and review

From the repository root, use the project Python environment with [pinned dependencies](../requirements.txt). The reviewer-package environment was Windows x64 with Python 3.13.2, NumPy 2.5.5, SciPy 1.18.1 and psutil 7.2.2. Run the two [G12 synthetic tests](../tests/test_g12_explicit_als.py) without MovieLens data:

```powershell
python -I -B -m unittest discover -s tests -p test_g12_explicit_als.py -v
```

The [reviewer ZIP on Drive](https://drive.google.com/drive/folders/1939rBxG6cIo5ZbRD3IXbGvEsGTe2OPs-) has its own README and supports the complete 16-test replay: two G12 tests, twelve G06 regressions and two archived Stage 3 ALS tests. The fresh archive replay recorded 16 passed, zero failed and zero skipped. The ZIP also contains the original and replay logs, SHA-256 records and proposed Handbook D3.1 wording.

All seven production module digests match the approved pins in the frozen configuration. The freeze SHA-256 is `c946b0fa10023ffd512589f521193a0b703dcbb609790a4ee265ca3af6027f35`. G12 used synthetic ratings and permitted aggregates. The historical full-data run was not repeated, and the results establish neither convergence nor recommendation relevance on their own. Detailed tuning and objective-trajectory interpretation belong to G13.
