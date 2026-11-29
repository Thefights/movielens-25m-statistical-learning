# Reproduce the G02 audit and G08 baseline verification

Run these commands from the repository root on Linux or Windows Subsystem for Linux (WSL) using Python 3.12. These checks use the approved MovieLens 25M snapshot in a local directory. Each run writes to a fresh output path.

## G02 · Data quality and feasibility

Install the audit dependencies in a dedicated virtual environment. If you already have the original MovieLens 25M files, point `RAW` to that directory. Otherwise, the optional acquisition command downloads the official archive, checks its publisher checksum, and extracts it to a new destination.

```bash
python -m pip install -r analysis/g02_data_audit/requirements.txt
work_dir=$(mktemp -d)
python analysis/g02_data_audit/get_data.py --dest "$work_dir/source"
RAW="$work_dir/source/ml-25m"
python analysis/g02_data_audit/audit.py --raw "$RAW" --out "$work_dir/g02"
python analysis/g02_data_audit/independent_verify.py --raw "$RAW" --evidence "$work_dir/g02"
python analysis/g02_data_audit/benchmark_io.py --raw "$RAW" --out "$work_dir/g02_loading_benchmark.json"
```

The audit checks all six source files, verifies that their input hashes stay stable, and records findings and resource measurements. The independent verifier checks the generated facts against the raw data. The optional loading benchmark measures CSV loading. Performance depends on the machine. The audit uses a 7.5 GiB RSS and 30-minute ceiling and uses Linux resource measurements. Run output stays in the working directory, which can contain local diagnostic extracts.

The accepted audit report, detailed findings and archived measurements are in [G02 evidence](https://drive.google.com/drive/folders/1R98ogb_dBgx040OqKTiiL-Un5UU_0P4d).

## G08 · Popularity-baseline verification

Use the locally generated G03 `ratings.csv.gz`. Follow the [G03 instructions](https://drive.google.com/drive/folders/1IR1SfCU68h--udDgO3zG3cNNpwx0ydo5) or run `python analysis/preprocessing/build_g03.py --raw /path/to/ml-25m --out /path/to/new_g03`. G08 checks the checksum of the underlying CSV. The G08 verifier imports the shared G05 evaluation module and checks its exact SHA-256.

The first command runs the synthetic fixture. The second compares the fitting counts, rank order and every Top-20 list with independent calculations using the 2018 validation cohort. It records aggregate counts and a ranking digest.

```bash
export OPENBLAS_NUM_THREADS=1
PYTHONPATH=. python tests/verify_g08.py
PYTHONPATH=. python tests/verify_g08.py /path/to/g03/ratings.csv.gz --out /path/to/new_g08_verification.json
```

The review used NumPy 2.3.5. Install that version in a dedicated verification environment if needed. The accepted result matched counts and ranks for 45,074 films and the Top-20 lists for all 5,402 eligible users. The [G08 evidence package](https://drive.google.com/file/d/1rLcaGx5aqYnFYwmWkEbU1PjWXBS4OKyy/view) records the original verification, source pins, and observed resource use.
