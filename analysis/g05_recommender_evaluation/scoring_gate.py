"""Validation-only scoring gate. Takes only a G05 development bundle."""
import argparse
import hashlib
import json
import os
import platform
import sys
import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

for var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"

import numpy as np
import psutil
import scipy
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import svds

from .evaluation import candidates, catalogue_popularity, rank

K, TILE, NEIGHBORS, RANK = 20, 2048, 40, 16
MEMORY_LIMIT = 1536 * 1024 ** 2
TIME_LIMIT = 1800
ALLOWED = {"validation_fit_csr.npz", "validation_eligible_users.npy", "manifest.json"}


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def stage():
    process = psutil.Process()
    baseline = process.memory_info().rss
    peak = [baseline]
    stop = threading.Event()

    def monitor():
        while not stop.wait(.01):
            peak[0] = max(peak[0], process.memory_info().rss)
            if peak[0] > MEMORY_LIMIT:
                print("RESOURCE STOP: RSS exceeded 1.5 GiB", file=sys.stderr, flush=True)
                os._exit(86)

    ensure(baseline < MEMORY_LIMIT, "Baseline RSS already exceeds resource limit")
    worker = threading.Thread(target=monitor, daemon=True)
    worker.start()
    started = time.perf_counter()
    metrics = {"rss_before_bytes": baseline}
    try:
        yield metrics
    finally:
        stop.set()
        worker.join()
        info = process.memory_info()
        metrics.update(seconds=time.perf_counter() - started,
                       peak_sampled_rss_bytes=max(peak[0], info.rss),
                       process_cumulative_peak_working_set_bytes=getattr(info, "peak_wset", None))


def load_bundle(folder):
    ensure(folder.name == "development" and {p.name for p in folder.iterdir()} == ALLOWED,
           "Expected an isolated development bundle with the three allowed files")
    ensure(all(p.is_file() and not p.is_symlink() and p.resolve().parent == folder for p in folder.iterdir()),
           "Development files must be regular files within the bundle")
    manifest = json.loads((folder / "manifest.json").read_bytes())
    ensure(manifest["only_pre_cutoff_rating_values"] and manifest["cutoff_utc"] == "2018-01-01"
           and set(manifest["files"]) == ALLOWED - {"manifest.json"}, "Invalid development manifest")
    for name, sha in manifest["files"].items():
        ensure(digest(folder / name) == sha, f"Development hash mismatch: {name}")
    with np.load(folder / "validation_fit_csr.npz", allow_pickle=False) as npz:
        ids = npz["movie_ids"]
        ratings = csr_matrix((npz["data"], npz["indices"], npz["indptr"]),
                             shape=(len(npz["indptr"]) - 1, len(ids)))
    users = np.load(folder / "validation_eligible_users.npy", allow_pickle=False)
    counts = np.diff(ratings.indptr)
    ensure(ratings.nnz == manifest["training_rows"] == 22_488_700
           and len(ids) == 45_074 and np.all(np.diff(ids) > 0)
           and len(users) == manifest["eligible_validation_users"] == 5_402
           and np.all(np.diff(users) > 0) and (counts[users] >= 5).all(), "Development population mismatch")
    return ratings, counts, ids, users, manifest


def m1_setup(ratings, counts):
    inverted = ratings.tocsc()
    means = np.divide(np.asarray(ratings.sum(axis=1)).ravel(), counts,
                      out=np.zeros(len(counts), dtype=np.float32), where=counts > 0)
    return inverted, means, np.sqrt(counts, dtype=np.float32)


def m1_scores(ratings, model, user):
    inverted, means, norms = model
    # Each posting is a single observed user–movie pair. Count overlap, ignoring values.
    overlap = np.bincount(inverted[:, ratings[user].indices].indices, minlength=ratings.shape[0])
    overlap[user] = 0
    neighbors = np.flatnonzero(overlap)
    similarity = (overlap[neighbors] / (norms[user] * norms[neighbors])).astype(np.float32)
    order = np.lexsort((neighbors, -similarity))[:NEIGHBORS]
    neighbors, similarity = neighbors[order], similarity[order]
    rows = ratings[neighbors]
    relative = np.repeat(np.arange(len(neighbors)), np.diff(rows.indptr))
    weights = similarity[relative]
    support = np.bincount(rows.indices, weights=weights, minlength=ratings.shape[1])
    numerator = np.bincount(rows.indices, weights=weights * (rows.data - means[neighbors][relative]),
                            minlength=ratings.shape[1])
    score = np.full(ratings.shape[1], np.nan)
    np.divide(numerator, support, out=score, where=support > 0)
    return score + means[user]


def m2_fit(ratings, seed):
    center = float(ratings.data.mean())
    centered = csr_matrix((ratings.data - center, ratings.indices, ratings.indptr),
                          shape=ratings.shape, copy=False)
    u, singular, vt = svds(centered, k=RANK, tol=1e-3, rng=np.random.default_rng(seed))
    return u * singular, np.ascontiguousarray(vt.T), center


def m2_scores(model, user, size):
    users, movies, center = model
    scores = np.empty(size, dtype=np.float32)
    for i in range(0, size, TILE):
        scores[i:i + TILE] = center + movies[i:i + TILE] @ users[user]
    return scores


def band(count):
    return "5–19" if count < 20 else "20–99" if count < 100 else "100+"


def tiled(keys, columns, values, width):
    for start in range(0, len(keys), width):
        yield keys[start:start + width], values[columns[start:start + width]]


def summarize(rows):
    timings = np.array([x[2] for x in rows])
    total = sum(x[0] for x in rows)
    finite = sum(x[1] for x in rows)
    result = dict(users=len(rows), candidate_positions=total, finite_positions=finite,
                  finite_coverage=finite / total, min_finite_per_user=min(x[1] for x in rows),
                  primary_scoring_ranking_seconds=float(timings.sum()),
                  median_seconds_per_user=float(np.median(timings)),
                  p90_seconds_per_user=float(np.percentile(timings, 90)))
    for cutoff in (10, 20):
        slots = [max(0, cutoff - x[1]) for x in rows]
        result[f"fallback_users_at_{cutoff}"] = sum(y > 0 for y in slots)
        result[f"fallback_slots_at_{cutoff}"] = sum(slots)
        result[f"slot_denominator_at_{cutoff}"] = cutoff * len(rows)
    return result


def score_all(fn, ratings, ids, users, counts, popularity, deadline):
    groups = {}
    result_hash = hashlib.sha256()
    universe = np.arange(len(ids))
    for index, user in enumerate(users):
        ensure(time.perf_counter() < deadline, "RESOURCE STOP: scoring exceeded 30 minutes")
        start = time.perf_counter()
        cols = candidates(universe, ratings[user].indices)
        keys = ids[cols]
        values = fn(user)
        ranking, finite = rank(keys, tiled(keys, cols, values, TILE), popularity, k=K)
        duration = time.perf_counter() - start
        second = rank(keys, tiled(keys, cols, values, 8192), popularity, k=K)
        ensure((ranking, finite) == second, f"Ranking differs with a different tile size: user {user}")
        ensure(set(ranking) <= set(keys), "Ranking contains an ineligible movie")
        if index % 450 == 0:
            repeat = fn(user)
            ensure(np.array_equal(values, repeat, equal_nan=True), f"Recomputed scores differ: user {user}")
        result_hash.update(np.asarray([user, *ranking], dtype="<i4").tobytes())
        groups.setdefault(band(counts[user]), []).append((len(keys), finite, duration))
        if (index + 1) % 1000 == 0:
            print(f"  {index + 1:,}/{len(users):,} users", flush=True)
    all_rows = [item for rows in groups.values() for item in rows]
    return dict(overall=summarize(all_rows), by_training_history={k: summarize(v) for k, v in groups.items()},
                deterministic_top20_sha256=result_hash.hexdigest(),
                checks=dict(all_lists_valid=True, all_users_two_tile_widths_match=True,
                            repeat_scorer_check_every_450_users=True))


def gate(folder, out):
    started = datetime.now(UTC).isoformat()
    deadline = time.perf_counter() + TIME_LIMIT
    with stage() as loading:
        ratings, counts, ids, users, manifest = load_bundle(folder)
        popularity, tail = catalogue_popularity(ratings.indices, ids)
    print("M1: scoring the full validation cohort", flush=True)
    with stage() as m1_preparation:
        m1 = m1_setup(ratings, counts)
    with stage() as m1_scoring:
        a = score_all(lambda user: m1_scores(ratings, m1, user), ratings, ids, users, counts, popularity, deadline)
    del m1
    print("M2: fixed rank-16 validation fit and full-cohort scoring", flush=True)
    with stage() as m2_preparation:
        m2 = m2_fit(ratings, manifest["seed"])
    with stage() as m2_scoring:
        b = score_all(lambda user: m2_scores(m2, user, len(ids)), ratings, ids, users, counts, popularity, deadline)
    ensure(a["overall"]["candidate_positions"] == b["overall"]["candidate_positions"] == 240_819_837,
           "Candidate volume differs from Phase 2")
    ensure(len(tail) == 42_882, "Training-only head/tail differs from Phase 2")
    result = dict(
        status="PASS", started_utc=started, ended_utc=datetime.now(UTC).isoformat(),
        development_path=str(folder), development_manifest_sha256=digest(folder / "manifest.json"),
        model_settings=dict(m1="binary cosine top-40 user neighbours; mean-adjusted ratings",
                            m2="rank-16 centered sparse SVD; fixed seed and tol=1e-3",
                            seed=manifest["seed"], single_numerical_thread=True,
                            ranking_tile_validation=[2048, 8192]),
        stage_measurements=dict(loading=loading, m1_preparation=m1_preparation, m1_scoring=m1_scoring,
                                m2_preparation=m2_preparation, m2_scoring=m2_scoring),
        m1=a, m2=b, resource_limits=dict(rss_bytes=MEMORY_LIMIT, seconds=TIME_LIMIT),
        environment=dict(python=platform.python_version(), executable=sys.executable,
                         numpy=np.__version__, scipy=scipy.__version__, psutil=psutil.__version__),
        code_sha256={p.name: digest(p) for p in sorted(Path(__file__).parent.glob("*.py"))},
        labels_read="pre-2018 fitting values only; no G03 or holdout label reader in the gate",
        performance_metrics_calculated=False,
    )
    with out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print("PASS: full-cohort scoring gate and ranking invariance checks", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ensure(not args.out.exists(), "Choose a fresh scoring evidence path")
    gate(args.development.resolve(), args.out.resolve())
