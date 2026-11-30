# Reproduce the MovieLens project locally

Run from the repository root in Linux or Windows Subsystem for Linux (WSL). G02 imports the Unix `resource` module. Use Python 3.12 for the commands below. The original final experiment used its own recorded environment and protected inputs.

## Environment and data

```bash
git rev-parse HEAD
python3.12 -m venv .venv-replay
source .venv-replay/bin/activate
python -m pip install -r analysis/g02_data_audit/requirements.txt matplotlib==3.10.8
python -m pip check
WORK="$(mktemp -d "$PWD/../movielens-replay.XXXXXX")"
python analysis/g02_data_audit/get_data.py --dest "$WORK/source"
RAW="$WORK/source/ml-25m"
```

If the six original CSVs are already available from [GroupLens](https://grouplens.org/datasets/movielens/25m/), set `RAW` to their directory and skip the download. Keep the originals read-only. Use a fresh output directory for every run. Stop the sequence if a command fails.

## Data audit, preparation, and EDA

```bash
python analysis/g02_data_audit/audit.py --raw "$RAW" --out "$WORK/g02"
python analysis/g02_data_audit/independent_verify.py --raw "$RAW" --evidence "$WORK/g02"
python analysis/preprocessing/build_g03.py --raw "$RAW" --out "$WORK/g03"
python analysis/preprocessing/build_g03.py --raw "$RAW" --out "$WORK/g03-repeat"
python analysis/preprocessing/verify_g03.py --raw "$RAW" --primary "$WORK/g03" --repeat "$WORK/g03-repeat" --report "$WORK/G03-validation.json"
MPLBACKEND=Agg python analysis/eda/g04_eda.py --data-dir "$WORK/g03" --out-dir "$WORK/g04"
```

G02 audits six CSV files. G03 writes six gzip CSVs and a manifest, and verifies 25,000,095 losslessly preserved ratings. Compare the decompressed CSV hash across environments. The two builds on one environment also check compressed bytes. G04 produces five PNG figures, a five-page PDF, evidence tables and reproducibility metadata. The separately maintained notebook is for exploration. G04 evidence

## Temporal partition and baseline

```bash
python -B -m analysis.g05_recommender_evaluation.partitions --processed "$WORK/g03" --out "$WORK/g05-stage1"
PYTHONPATH=. python -B tests/verify_g08.py
PYTHONPATH=. python -B tests/verify_g08.py "$WORK/g03/ratings.csv.gz" --out "$WORK/G08.json"
```

The partition command records row membership and exports only pre-2018 ratings to its development bundle. It does not supply the approved Option C validation positives or the final test bundle. Compare the partition counts with the frozen protocol. A fresh manifest records the current environment and revision, so its byte hash may differ. G08 verifies fitting counts and rankings for 45,074 films and the ordered Top-20 lists of all 5,402 eligible validation users. [G06 protocol](G06_Shared_Recommendation_Evaluation_Protocol.md) · G07 leakage evidence

## Model checks and frozen tables

Use the internal project task board to locate the current reviewer archives. Extract the G09 reviewer archive into a separate directory. From the extracted directory, run the 12 G06 protocol tests against the included byte-pinned sources.

```bash
python -I -B -m unittest discover -s tests -p test_g06_evaluation_protocol.py -v
```


```bash
python -B -m unittest discover -s tests -p test_g10_frozen_m1.py -v
python -B -m unittest discover -s tests -p test_g12_explicit_als.py -v
```

The G06, G10 and G12 commands run 12, 8 and 2 tests respectively. G12's full evidence replay also includes two historical ALS tests. Preserve checkout bytes for the G05 SHA-256 checks. The repository's `.gitattributes` records the relevant paths. The published aggregate and the reviewer archive have different line endings. Use the archive copy for its byte-pinned checks.

| Evidence | Replay scope |
|---|---|
| G09 | Synthetic tests and published validation baseline. The full 2018 relevance benchmark requires the custodian's approved Option C bundle. |
| G11 | M1 configuration selection, checkpoint references and final diagnostics. Follow the ZIP README using the three upstream reviewer archives. |
| G12 | Source integrity and the 16-test evidence replay. |
| G13 | M2 selection and diagnostics. From the extracted directory run `python -I -B reports/verify_g13_aggregate.py .`. |
| G14 | Reconcile the frozen 2018/2019 comparison tables and published confidence-interval bounds. The ZIP README identifies the Python verifier embedded in its QA log. |

## Full historical replay

The original experiment needs the approved Stage 3 validation bundle and configuration, the Stage 4 fitting and test bundles and recommendation checkpoints, and the Stage 5 table and figure build script and inputs. The reviewer ZIPs contain public aggregates, manifests and historical verification source. They omit the controlled payloads. Some historical commands use the older `analysis.g05` import layout. For full replay, record the authorized bundle locations, expected hashes, archived environment, commands and fresh output paths in G19. Keep any results from a new run outside the frozen evidence.

The aggregate replay does not recompute per-user outcomes or bootstrap draws. The first-ever 2019 label access and complete M2 objective histories remain subject to the limitations accepted in G13/G14. [Frozen aggregate](G05_Aggregate_Evaluation_Results.json) · G19
