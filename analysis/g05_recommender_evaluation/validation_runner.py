"""Initialize the Option C runner or execute a separately authorized validation run."""
import argparse
from itertools import product
from pathlib import Path
import sys

from .scoring_gate import band, m1_setup, stage, tiled
import numpy as np

from . import evaluation as ev
from .explicit_als import MAX_SWEEPS, fit
from .option_c_preflight import CONFIG, open_audit, load


def grid():
    return {
        "M0": [{}],
        "M1": [dict(k=k, shrinkage=g) for k, g in product(CONFIG["m1_neighbors"], CONFIG["m1_shrinkage"])],
        "M2": [dict(rank=d, penalty=value) for d, value in product(CONFIG["m2_rank"], CONFIG["m2_penalty"])],
    }


def neighborhood_scores(ratings, model, user, *, k, shrinkage):
    postings, means, norms = model
    seen = ratings.indices[ratings.indptr[user]:ratings.indptr[user + 1]]
    overlap = np.bincount(postings[:, seen].indices, minlength=ratings.shape[0])
    neighbors = np.flatnonzero(overlap >= CONFIG["m1_min_overlap"])
    neighbors = neighbors[neighbors != user]
    common = overlap[neighbors].astype(np.float64)
    weights = common / (norms[user] * norms[neighbors]) * common / (common + shrinkage)
    order = np.lexsort((neighbors, -weights))[:k]
    neighbors, weights = neighbors[order], weights[order]
    observed = ratings[neighbors]
    owner = np.repeat(np.arange(len(neighbors)), np.diff(observed.indptr))
    weight = weights[owner]
    support = np.bincount(observed.indices, weights=weight, minlength=ratings.shape[1])
    total = np.bincount(observed.indices, weights=weight * (observed.data - means[neighbors][owner]),
                        minlength=ratings.shape[1])
    scores = np.full(ratings.shape[1], np.nan)
    np.divide(total, support, out=scores, where=support > 0)
    return means[user] + scores


def validate_configuration(family, settings, data, support):
    ratings, items, users, positive_users, positive_movies, _ = data
    popularity, tail, positive_map = support
    universe = np.arange(len(items))
    objective = None
    with stage() as measurement:
        if family == "M0":
            counts = np.bincount(ratings.indices, minlength=len(items))
            scorer = lambda user: counts
        elif family == "M1":
            postings, means, _ = m1_setup(ratings, np.diff(ratings.indptr))
            model = postings, means, np.sqrt(np.diff(ratings.indptr), dtype=np.float64)
            scorer = lambda user: neighborhood_scores(ratings, model, user, **settings)
        else:
            user_factors, item_factors, mean, objective = fit(ratings, **settings, seed=CONFIG["seed"])
            scorer = lambda user: mean + user_factors[user, 0] + item_factors[:, 0] + item_factors[:, 1:] @ user_factors[user, 1:]
        rankings, per_user, diagnostics = [], {}, {}
        for user in users:
            seen = ratings.indices[ratings.indptr[user]:ratings.indptr[user + 1]]
            columns = ev.candidates(universe, seen)
            keys = items[columns]
            ranking, finite = ev.rank(keys, tiled(keys, columns, scorer(user), 2048), popularity)
            rankings.append(ranking)
            per_user[int(user)] = ev.relevance_metrics(ranking, keys, positive_map.get(int(user), ()))
            bucket = diagnostics.setdefault(band(len(seen)), dict(users=0, candidates=0, finite=0,
                                            fallback_users_10=0, fallback_users_20=0,
                                            fallback_slots_10=0, fallback_slots_20=0))
            bucket["users"] += 1
            bucket["candidates"] += len(keys)
            bucket["finite"] += finite
            for k in (10, 20):
                bucket[f"fallback_users_{k}"] += int(finite < k)
                bucket[f"fallback_slots_{k}"] += max(0, k - finite)
        if sum(value is not None for value in per_user.values()) != len(np.unique(positive_users)):
            raise ValueError("Relevance cohort changed during scoring")
        summary = ev.macro_metrics(per_user) | ev.exposure_metrics(rankings, items, tail)
    return dict(settings=settings, metrics=summary, diagnostics=diagnostics, objective=objective,
                measurement=measurement), per_user


def select(rows, family):
    best = max(result[0]["metrics"]["recall_at_10"] for result in rows)
    size, regularizer = ("k", "shrinkage") if family == "M1" else ("rank", "penalty")
    tied = [result for result in rows if best - result[0]["metrics"]["recall_at_10"] <= CONFIG["tie_tolerance"]]
    return min(tied, key=lambda result: (result[0]["settings"][size], -result[0]["settings"][regularizer]))


def run_validation(data):
    ratings, items, _, positive_users, positive_movies, _ = data
    priority, tail = ev.catalogue_popularity(ratings.indices, items)
    positives = {}
    for user, item in zip(positive_users, positive_movies, strict=True):
        positives.setdefault(int(user), []).append(int(item))
    support = priority, tail, positives
    baseline, baseline_users = validate_configuration("M0", {}, data, support)
    result = {"M0": baseline}
    for family in ("M1", "M2"):
        successful, failed = [], []
        for settings in grid()[family]:
            try:
                successful.append(validate_configuration(family, settings, data, support))
            except (FloatingPointError, np.linalg.LinAlgError) as error:
                failed.append(dict(settings=settings, failure=str(error)))
        if not successful:
            raise ValueError(f"No valid configuration for {family}: {failed}")
        selected, paired = select(successful, family)
        differences = ev.paired_differences(baseline_users, paired)
        delta = np.array([row["recall_at_10"] for row in differences.values()])
        rng = np.random.default_rng(CONFIG["bootstrap_seed"])
        bootstrap = [rng.choice(delta, size=len(delta), replace=True).mean() for _ in range(2000)]
        result[family] = dict(configurations=[row for row, _ in successful], failures=failed,
                              selected=selected["settings"], paired_recall_delta=delta.mean(),
                              paired_recall_delta_ci=np.percentile(bootstrap, [2.5, 97.5]).tolist(),
                              paired_user_recall_delta={user: row["recall_at_10"]
                                                        for user, row in differences.items()})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "config", "audit"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    for name in ("manifest-sha256", "config-sha256"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--run-validation", action="store_true", help="Requires separate tuning approval")
    args = parser.parse_args()
    if MAX_SWEEPS != CONFIG["m2_sweeps"]:
        parser.error("Installed ALS policy differs from frozen configuration")
    with open_audit(args) as audit:
        data = load(args.bundle, args.manifest_sha256, args.config, args.config_sha256)
        manifest = data[-1]
        audit.update(input_hashes=manifest["files"], provenance=manifest["provenance"],
                     counts=manifest["counts"], grid=grid(), mode="validation" if args.run_validation else "initialize")
        if args.run_validation:
            audit["results"] = run_validation(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
