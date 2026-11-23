"""Stream the official G05 row membership and a label-isolated development bundle."""
import argparse
import bisect
import csv
import gzip
import hashlib
import json
import platform
import subprocess
import tempfile
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
NAMES = ("validation_fit", "validation", "refit_bridge", "final_test", "after_evaluation")
DATES = ("2018-01-01", "2018-11-01", "2019-01-01", "2019-11-01")
CUTS = tuple(int(datetime.fromisoformat(d).replace(tzinfo=UTC).timestamp()) for d in DATES)
EXPECTED = (22_488_700, 1_052_013, 258_748, 1_134_170, 66_464)
COHORTS = {"validation": (5_402, 277_806, 4_966, 18, 45_074, 770_777, 3_430, 31_294),
           "final_test": (4_792, 252_610, 5_403, 16, 52_057, 877_946, 3_614, 30_944)}
USERS = 162_541
SEED = 20261122
PHASE2_SHA = "59fdec918fa56e272c2ab51c1694b0bfe1c908225bc87cfce3025458b3cba2db"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def scan_ratings(path, movies, *, expected=EXPECTED, max_user=USERS):
    """Read keys and timestamps across the snapshot, and rating values in code 0 only."""
    n = sum(expected)
    codes = bytearray(n)
    users = [[0] * (max_user + 1) for _ in NAMES]
    items = [[0] * len(movies) for _ in NAMES]
    lookup = {int(movie): i for i, movie in enumerate(movies)}
    values = np.empty(expected[0], dtype=np.float32)
    columns = np.empty(expected[0], dtype=np.int32)
    fit_count = 0
    seen = 0
    previous = (0, 0)
    with gzip.open(path, "rb") as stream:
        require(next(stream).rstrip(b"\r\n") == b"userId,movieId,rating,timestamp", "Unexpected header")
        for index, line in enumerate(stream):
            prefix, _, stamp = line.rpartition(b",")
            user_key, _, remaining = prefix.partition(b",")
            movie_key, _, rating_field = remaining.partition(b",")
            user, movie, moment = int(user_key), int(movie_key), int(stamp)
            if index >= n or not 0 < user <= max_user or (user, movie) <= previous:
                raise ValueError(f"Unexpected row count, user key, ordering or duplicate pair at ordinal {index}")
            previous = user, movie
            col = lookup[movie]
            partition = bisect.bisect_right(CUTS, moment)
            codes[index] = partition
            users[partition][user] += 1
            items[partition][col] += 1
            if partition == 0:
                value = float(rating_field)
                if fit_count >= expected[0] or not .5 <= value <= 5 or not (value * 2).is_integer():
                    raise ValueError(f"Unexpected training count or rating at ordinal {index}")
                values[fit_count], columns[fit_count] = value, col
                fit_count += 1
            seen += 1
    require(seen == n and fit_count == expected[0], "G03 training or total row count mismatch")
    codes = np.frombuffer(codes, dtype=np.uint8)
    require(np.bincount(codes, minlength=len(NAMES)).tolist() == list(expected), "Partition counts differ")
    return codes, np.asarray(users, dtype=np.int64), np.asarray(items, dtype=np.int64), values, columns


def cohorts(user_counts, movie_counts):
    evidence, eligible_ids = {}, {}
    for name, holdout, end_fit in (("validation", 1, 1), ("final_test", 3, 3)):
        training, held = user_counts[:end_fit].sum(axis=0), user_counts[holdout]
        train_m, test_m = movie_counts[:end_fit].sum(axis=0), movie_counts[holdout]
        cold, short = (held > 0) & (training == 0), (held > 0) & (training > 0) & (training < 5)
        eligible = (held > 0) & (training >= 5)
        eligible_ids[name] = np.flatnonzero(eligible).astype(np.int32)
        row = (int(eligible.sum()), int(held[eligible].sum()), int(cold.sum()), int(short.sum()),
               int((train_m > 0).sum()), int(held[cold].sum()), int(held[short].sum()),
               int(test_m[train_m == 0].sum()))
        require(row == COHORTS[name], f"Phase 2 cohort reconciliation failed for {name}: {row}")
        require(row[1] + row[5] + row[6] == int(held.sum()), f"User exclusion rows do not sum: {name}")
        evidence[name] = dict(zip(
            ("eligible_users", "eligible_users_window_rows", "cold_users", "warm_users_under_five",
             "training_catalogue_movies", "cold_user_rows", "warm_users_under_five_rows",
             "window_rows_on_cold_movies_all_users"), row, strict=True))
        evidence[name].update(window_users=int((held > 0).sum()), window_movies=int((test_m > 0).sum()),
                              window_cold_movies=int(((train_m == 0) & (test_m > 0)).sum()))
    return evidence, eligible_ids


def source_info(folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())["tables"]
    config_path = REPO / "analysis/preprocessing/g03_config.json"
    config = json.loads(config_path.read_bytes())["tables"]
    result = {}
    for name, rows in (("ratings.csv", sum(EXPECTED)), ("movies.csv", 62_423)):
        path = folder / f"{name}.gz"
        entry = manifest[name]
        digest = sha256(path)
        require(digest == entry["output_sha256"] and entry["canonical_sha256"] == config[name]["sha256"]
                and entry["output_rows"] == config[name]["rows"] == rows, f"G03 provenance mismatch: {name}")
        result[name] = dict(path=str(path), bytes=path.stat().st_size, compressed_sha256=digest,
                            recorded_canonical_sha256=entry["canonical_sha256"], rows=rows)
    return result


def build(folder, output):
    require(not output.exists(), "Choose a fresh output directory")
    require(not output.is_relative_to(folder) and not folder.is_relative_to(output), "G03 paths are protected")
    require(not output.is_relative_to(folder.parent.parent / "raw"), "Raw paths are protected")
    source = source_info(folder)
    with gzip.open(folder / "movies.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        movies = sorted(int(row["movieId"]) for row in csv.DictReader(stream, strict=True))
    require(len(movies) == len(set(movies)) == 62_423 and movies[0] > 0, "Invalid movie catalogue")
    codes, users, items, values, columns = scan_ratings(folder / "ratings.csv.gz", movies)
    populations, eligible = cohorts(users, items)
    warm = np.flatnonzero(items[0])
    compact = np.full(len(movies), -1, dtype=np.int32)
    compact[warm] = np.arange(len(warm), dtype=np.int32)
    repo_git = ["git", "-c", f"safe.directory={REPO.as_posix()}", "-C", str(REPO), "rev-parse", "HEAD"]
    base = subprocess.check_output(repo_git, text=True).strip()
    code_hashes = {p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".g05-", dir=output.parent) as tmp:
        stage = Path(tmp) / "release"
        dev = stage / "development"
        membership = stage / "membership"
        dev.mkdir(parents=True)
        membership.mkdir()
        np.save(membership / "ratings_partition_codes.npy", codes, allow_pickle=False)
        np.save(membership / "final_eligible_users.npy", eligible["final_test"], allow_pickle=False)
        np.savez(dev / "validation_fit_csr.npz", data=values, indices=compact[columns],
                 indptr=np.r_[0, np.cumsum(users[0], dtype=np.int64)].astype(np.int32),
                 movie_ids=np.asarray(movies, dtype=np.int32)[warm])
        np.save(dev / "validation_eligible_users.npy", eligible["validation"], allow_pickle=False)
        development = dict(
            only_pre_cutoff_rating_values=True, cutoff_utc=DATES[0], seed=SEED,
            files={p.name: sha256(p) for p in dev.iterdir()},
            training_rows=EXPECTED[0], eligible_validation_users=COHORTS["validation"][0],
            code_hashes=code_hashes, git_base_revision=base,
        )
        write_json(dev / "manifest.json", development)
        partition_hashes = [hashlib.sha256() for _ in NAMES]
        for start in range(0, len(codes), 500_000):
            block = codes[start:start + 500_000]
            for code, hasher in enumerate(partition_hashes):
                ordinals = (np.flatnonzero(block == code) + start).astype("<u4")
                hasher.update(ordinals.tobytes())
        manifest = dict(
            dataset=source, utc_boundaries=list(DATES), boundary_convention="start inclusive, end exclusive",
            ordinal_definition="Zero-based CSV record ordinal excluding header in exact hashed G03 ratings file",
            partitions={name: dict(code=i, rows=EXPECTED[i], ordinal_sha256=h.hexdigest())
                        for i, (name, h) in enumerate(zip(NAMES, partition_hashes, strict=True))},
            partition_hash_encoding="Ascending zero-based ordinals encoded as little-endian uint32 bytes",
            final_refit_partition_codes=[0, 1, 2], cohorts=populations,
            label_isolation="Only code 0 labels exported. Validation/final/refit bridge membership has no labels; no final release or scoring reader is provided.",
            phase2_evidence_sha256=PHASE2_SHA, git_base_revision=base, code_hashes=code_hashes, seed=SEED,
            environment=dict(python=platform.python_version(), numpy=version("numpy"),
                             scipy=version("scipy"), psutil=version("psutil")),
            artifacts={p.relative_to(stage).as_posix(): sha256(p) for p in stage.rglob("*") if p.is_file()},
        )
        write_json(stage / "manifest.json", manifest)
        stage.rename(output)
    print(f"Published disjoint membership and pre-2018-only development bundle at {output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, default=REPO / "data/processed/g03")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.processed.resolve(), args.out.resolve())
