"""Verify the project's M0 recommender on fitting data and the 2018 cohort."""
import argparse
import csv
from collections import Counter
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import platform
import resource
import time

import numpy as np

from analysis.g05_recommender_evaluation import evaluation as ev

COMMIT = "0d7633fc047227dd1c6171a538760e9b09ee895a"
EVALUATION_SHA = "b3439cceda08f8c5bd840893dc945e91f5fc1dcc11ec506e7b919b53c29c3b0e"
RATINGS_SHA = "9c85525758597dca76e8d98cebb9c13e018c2317b09a0878b6d383179526e385"
HEADER = b"userId,movieId,rating,timestamp"
FIT_END = int(datetime.fromisoformat("2018-01-01T00:00:00+00:00").timestamp())
VAL_END = int(datetime.fromisoformat("2018-11-01T00:00:00+00:00").timestamp())
EXPECTED = {
    "snapshot_rows": 25_000_095, "fit_rows": 22_488_700,
    "validation_rows": 1_052_013, "fit_movies": 45_074,
    "eligible_users": 5_402, "candidate_positions": 240_819_837,
}
MAX_USER = 162_541
K = 20
TILE = 2048


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fit_input(path):
    """Hash decompressed bytes and retain only pre-cutoff movie histories."""
    digest = hashlib.sha256()
    movies = np.empty(EXPECTED["fit_rows"], dtype=np.int32)
    history = np.zeros(MAX_USER + 1, dtype=np.int64)
    active = np.zeros(MAX_USER + 1, dtype=bool)
    previous = (0, 0)
    rows = fit_rows = validation_rows = 0

    with gzip.open(path, "rb") as stream:
        line = next(stream)
        require(line.rstrip(b"\r\n") == HEADER, "Unexpected G03 header")
        digest.update(line)
        for line in stream:
            digest.update(line)
            prefix, _, timestamp = line.rpartition(b",")
            user_token, _, remainder = prefix.partition(b",")
            movie_token, _, _ = remainder.partition(b",")
            user, movie, moment = int(user_token), int(movie_token), int(timestamp)
            if not (1 <= user <= MAX_USER and 0 < movie < 2**31):
                raise ValueError(f"Unexpected user or movie ID on row {rows + 1}")
            if (user, movie) <= previous:
                raise ValueError(f"Duplicate or unordered user/movie pair on row {rows + 1}")
            previous = user, movie
            rows += 1
            if moment < FIT_END:
                movies[fit_rows] = movie
                fit_rows += 1
                history[user] += 1
            elif moment < VAL_END:
                active[user] = True
                validation_rows += 1

    require(digest.hexdigest() == RATINGS_SHA, "G03 uncompressed ratings SHA-256 mismatch")
    require(
        (rows, fit_rows, validation_rows) ==
        (EXPECTED["snapshot_rows"], EXPECTED["fit_rows"], EXPECTED["validation_rows"]),
        "Snapshot or fitting/validation row count differs from G05",
    )
    offsets = np.r_[0, np.cumsum(history)]
    return movies, offsets, np.flatnonzero(active & (history >= 5))


def reference_input(path):
    """Independent CSV pass using Counter and an ordering by plain Python tuples."""
    counts = Counter()
    history = Counter()
    activity = set()
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        rows = csv.reader(stream)
        require(next(rows) == HEADER.decode().split(","), "Unexpected reference header")
        for user, movie, _rating_field, timestamp in rows:
            moment = int(timestamp)
            if moment < FIT_END:
                counts[int(movie)] += 1
                history[int(user)] += 1
            elif moment < VAL_END:
                activity.add(int(user))
    ranking = sorted(counts, key=lambda movie: (-counts[movie], movie))
    cohort = sorted(user for user in activity if history[user] >= 5)
    return counts, ranking, cohort


def model_inputs(fit_movies):
    catalogue = np.unique(fit_movies)
    columns = np.searchsorted(catalogue, fit_movies)
    popularity, _ = ev.catalogue_popularity(columns, catalogue)
    return catalogue, np.bincount(columns, minlength=len(catalogue)), popularity


def recommend(catalogue, counts, popularity, seen):
    candidates = ev.candidates(catalogue, seen)
    if len(candidates) < K:
        raise ValueError(f"Fewer than {K} eligible unseen movies: {len(candidates)}")
    scores = counts[np.searchsorted(catalogue, candidates)]
    batches = ((candidates[start:start + TILE], scores[start:start + TILE])
               for start in range(0, len(candidates), TILE))
    ranking, finite = ev.rank(candidates, batches, popularity, k=K)
    return ranking, finite, candidates


def fixture():
    fit = np.array(
        list(range(1, 33)) + list(range(1, 7)) +
        list(range(1, 6)) * 2 + list(range(1, 5)),
        dtype=np.int32,
    )
    catalogue, counts, popularity = model_inputs(fit)
    seen = np.arange(1, 6, dtype=np.int32)
    test_history = np.array([0, 5, 32, 6], dtype=np.int64)
    test_offsets = np.r_[0, np.cumsum(test_history)]
    require((test_offsets[1], test_offsets[2], test_offsets[3]) == (0, 5, 37),
            "Fixture user offsets")
    ranking, finite, _ = recommend(catalogue, counts, popularity, seen)
    require(ranking == list(range(6, 26)) and finite == 27, "Fixture ranking mismatch")
    require(ranking[:10] == list(range(6, 16)), "Fixture Top-10 prefix mismatch")
    require(len(set(ranking)) == K and not set(ranking).intersection(seen), "Fixture seen/duplicate leak")
    expected = Counter(fit)
    require(counts.tolist() == [expected[int(movie)] for movie in catalogue], "Fixture counts")
    try:
        recommend(catalogue, counts, popularity, catalogue)
    except ValueError as error:
        require(str(error) == "Fewer than 20 eligible unseen movies: 0", "Unexpected shortage diagnostic")
    else:
        raise ValueError("Expected a shortage diagnostic")


def run(path):
    start = time.monotonic()
    fit_movies, offsets, cohort = fit_input(path)
    catalogue, counts, popularity = model_inputs(fit_movies)
    reference_counts, reference_order, reference_cohort = reference_input(path)
    require(len(catalogue) == EXPECTED["fit_movies"], "Fitting catalogue size mismatch")
    require(len(cohort) == EXPECTED["eligible_users"], "Eligible cohort size mismatch")
    require(cohort.tolist() == reference_cohort, "Independent eligibility mismatch")
    require(popularity.tolist() == reference_order, "Independent full popularity order differs")
    require(counts.tolist() == [reference_counts[int(movie)] for movie in catalogue],
            "Independent full fitting counts differ")

    rankings_digest = hashlib.sha256()
    positions = 0
    min_candidates = len(catalogue)
    candidate_sample = []
    sample_indices = set(np.linspace(0, len(cohort) - 1, 20, dtype=int))
    for i, user in enumerate(cohort):
        seen = fit_movies[offsets[user]:offsets[user + 1]]
        ranking, finite, candidates = recommend(catalogue, counts, popularity, seen)
        expected_size = len(catalogue) - len(seen)
        require(len(candidates) == expected_size and finite == expected_size,
                f"Candidate or finite score count differs at eligible user position {i}")
        require(len(ranking) == len(set(ranking)) == K, f"Invalid Top-20 at position {i}")
        require(not np.isin(ranking, seen).any() and np.isin(ranking, catalogue).all(),
                f"Seen or out-of-catalogue film at position {i}")
        seen_set = set(seen)
        oracle = []
        for movie in reference_order:
            if movie not in seen_set:
                oracle.append(movie)
                if len(oracle) == K:
                    break
        require(ranking == oracle and ranking[:10] == oracle[:10],
                f"Independent Top-20 or Top-10 differs at position {i}")
        rankings_digest.update(("\n" + ",".join(map(str, ranking))).encode("ascii"))
        positions += len(candidates)
        min_candidates = min(min_candidates, len(candidates))
        if i in sample_indices:
            candidate_sample.append({"eligible_user_position": i, "candidate_count": len(candidates)})
    require(positions == EXPECTED["candidate_positions"], "Candidate-position total differs from G05")
    return {
        "B01": "PASS", "B02": "PASS", "expected_and_reconciled": EXPECTED,
        "ratings_csv_sha256": RATINGS_SHA,
        "evaluation_py_sha256": EVALUATION_SHA,
        "upstream_source_commit": COMMIT,
        "source_provenance": "Exact SHA-256-verified module from the pinned GitHub commit",
        "fit_cutoff_utc": "2018-01-01T00:00:00Z",
        "validation_end_exclusive_utc": "2018-11-01T00:00:00Z",
        "movies_matched_in_count_and_rank": len(catalogue),
        "users_matched_in_top20": len(cohort),
        "unique_unseen_top20_slots": len(cohort) * K,
        "min_candidates": min_candidates, "shortage_users": 0,
        "candidate_count_sample": candidate_sample,
        "rankings_sha256": rankings_digest.hexdigest(),
        "k": [10, 20], "python": platform.python_version(),
        "numpy": np.__version__, "elapsed_seconds": round(time.monotonic() - start, 3),
        "peak_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ratings", type=Path, nargs="?")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    require(hashlib.sha256(Path(ev.__file__).read_bytes()).hexdigest() == EVALUATION_SHA,
            "Shared evaluation.py SHA-256 mismatch")
    fixture()
    if args.ratings is None:
        require(args.out is None, "A full run requires a G03 ratings file")
        print("Python fixture passed")
        return
    require(args.out is not None, "Specify a new JSON path with --out")
    require(not args.out.exists(), "Choose a new output path")
    result = run(args.ratings)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(f"G08 verification passed; evidence saved to {args.out}")


if __name__ == "__main__":
    main()
