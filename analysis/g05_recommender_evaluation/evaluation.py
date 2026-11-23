"""Shared deterministic candidate, ranking, and ranking metric contract."""
import numpy as np


def candidates(catalogue, seen):
    """Catalogue and seen are unique, ordered movie keys from permitted fitting data."""
    return np.setdiff1d(catalogue, seen, assume_unique=True)


def rank(candidates, batches, popularity_order, *, k=20):
    """Consume candidate scores exactly once, including nonfinite scores."""
    if len(candidates) < k or np.any(np.diff(candidates) <= 0):
        raise ValueError("Candidate keys must be sorted and unique, with at least K candidates")
    best_ids = np.empty(0, dtype=candidates.dtype)
    best_scores = np.empty(0, dtype=np.float64)
    offset = finite_count = 0
    for ids, scores in batches:
        end = offset + len(ids)
        scores = np.asarray(scores)
        if scores.shape != ids.shape or not np.array_equal(ids, candidates[offset:end]):
            raise ValueError("Scores must cover the ordered common candidate universe exactly once")
        offset = end
        keep = np.isfinite(scores)
        finite_count += int(keep.sum())
        ids = np.r_[best_ids, ids[keep]]
        scores = np.r_[best_scores, scores[keep]]
        order = np.lexsort((ids, -scores))[:k]
        best_ids, best_scores = ids[order], scores[order]
    if offset != len(candidates):
        raise ValueError("Missing candidate score rows")
    ranking = best_ids.tolist()
    if len(ranking) < k:
        available = set(candidates) - set(ranking)
        for item in popularity_order:
            if item in available:
                ranking.append(int(item))
                available.remove(item)
                if len(ranking) == k:
                    break
    if len(ranking) != k or len(set(ranking)) != k:
        raise ValueError("Invalid or short recommendation list after fallback")
    return ranking, finite_count


def relevance_metrics(ranking, candidate_ids, observed_positives):
    """None denotes an ineligible user for the shared relevance cohort."""
    universe = set(candidate_ids)
    positives = universe & set(observed_positives)
    if len(ranking) != 20 or len(set(ranking)) != 20 or not set(ranking) <= universe:
        raise ValueError("Expected 20 unique common candidates")
    if not positives:
        return None
    hits10 = len(set(ranking[:10]) & positives)
    hits20 = len(set(ranking) & positives)
    return dict(recall_at_10=hits10 / len(positives), precision_at_10=hits10 / 10,
                recall_at_20=hits20 / len(positives))


def observed_positive_movies(ratings_by_movie):
    if any(not np.isfinite(value) or not .5 <= value <= 5 or value * 2 != round(value * 2)
           for value in ratings_by_movie.values()):
        raise ValueError("Invalid observed rating")
    return {movie for movie, value in ratings_by_movie.items() if value >= 4}


def macro_metrics(per_user):
    rows = [row for row in per_user.values() if row is not None]
    if not rows:
        raise ValueError("No users with eligible observed positives")
    return {key: float(np.mean([row[key] for row in rows])) for key in rows[0]}


def exposure_metrics(rankings, catalogue, tail, *, k=10):
    universe, tail = set(catalogue), set(tail)
    if not rankings or not universe or not tail <= universe:
        raise ValueError("Invalid exposure population")
    seen, tail_slots = set(), 0
    for ranking in rankings:
        items = ranking[:k]
        if len(items) != k or len(set(items)) != k or not set(items) <= universe:
            raise ValueError("Invalid recommendation list for exposure")
        seen.update(items)
        tail_slots += sum(item in tail for item in items)
    return dict(distinct_recommended=len(seen), coverage=len(seen) / len(universe),
                tail_slots=tail_slots, tail_slot_share=tail_slots / (k * len(rankings)),
                distinct_tail=len(seen & tail))


def paired_differences(baseline, personalized):
    if baseline.keys() != personalized.keys():
        raise ValueError("Model comparisons require identical user cohorts")
    differences = {}
    for user in sorted(baseline):
        first, second = baseline[user], personalized[user]
        if first is None and second is None:
            continue
        if first is None or second is None or first.keys() != second.keys():
            raise ValueError("Per-user relevance eligibility or metrics differ")
        differences[user] = {key: second[key] - first[key] for key in first}
    return differences


def catalogue_popularity(indices, movie_ids):
    counts = np.bincount(indices, minlength=len(movie_ids))
    if (counts <= 0).any() or not np.all(movie_ids[:-1] < movie_ids[1:]):
        raise ValueError("Expected unique sorted train-observed movies")
    order = np.lexsort((movie_ids, -counts))
    head = int(np.searchsorted(5 * np.cumsum(counts[order]), 4 * int(counts.sum())) + 1)
    return movie_ids[order], movie_ids[order[head:]]
