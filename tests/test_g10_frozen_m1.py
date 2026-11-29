"""Targeted synthetic verification of the shared frozen M1 scoring path."""

import math
import unittest

import numpy as np
from scipy.sparse import csr_matrix

from analysis.g05_recommender_evaluation import evaluation as evaluation
from analysis.g05_recommender_evaluation.scoring_gate import m1_setup, tiled
from analysis.g05_recommender_evaluation.validation_runner import (
    CONFIG,
    neighborhood_scores,
    validate_configuration,
)


def sparse_histories(histories, movie_count):
    users, columns, values = [], [], []
    for user, history in histories.items():
        for column, rating in history.items():
            users.append(user)
            columns.append(column)
            values.append(rating)
    return csr_matrix(
        (np.array(values, dtype=np.float32), (users, columns)),
        shape=(max(histories) + 1, movie_count),
    )


def fitting_model(ratings):
    counts = np.diff(ratings.indptr)
    postings, means, _ = m1_setup(ratings, counts)
    return postings, means, np.sqrt(counts, dtype=np.float64)


class FrozenM1Checks(unittest.TestCase):
    def setUp(self):
        self.histories = {
            4: {0: 4, 1: 2, 2: 5},
            9: {0: 5, 1: 3, 3: 1, 4: 5},
            12: {0: 1, 1: 2, 2: 3, 3: 5, 5: 4},
            15: {0: 4, 6: 5},
            17: {7: 3},
        }
        self.items = np.array([11, 19, 27, 32, 45, 59, 152, 310])
        self.ratings = sparse_histories(self.histories, len(self.items))
        self.model = fitting_model(self.ratings)

    def scores(self, user=4, k=20, shrinkage=0):
        return neighborhood_scores(self.ratings, self.model, user, k=k, shrinkage=shrinkage)

    def test_sparse_fitting_structure_preserves_noncontiguous_ids(self):
        ratings = self.ratings
        self.assertTrue(ratings.has_canonical_format)
        self.assertEqual(ratings.nnz, 15)
        self.assertEqual(ratings[4].nnz, 3)
        self.assertEqual(ratings[5].nnz, 0)
        self.assertEqual(self.items[ratings[9].indices].tolist(), [11, 19, 32, 45])
        self.assertEqual(self.model[0].format, "csc")
        self.assertEqual(self.model[0].nnz, 15)
        self.assertAlmostEqual(float(self.model[1][9]), 3.5)

    def test_mean_centering_and_binary_cosine_against_hand_calculation(self):
        target_mean = 11 / 3
        for shrinkage in (0, 10):
            with self.subTest(shrinkage=shrinkage):
                weight9 = 2 / math.sqrt(3 * 4) * (2 / (2 + shrinkage))
                weight12 = 3 / math.sqrt(3 * 5) * (3 / (3 + shrinkage))
                expected = target_mean + (-2.5 * weight9 + 2 * weight12) / (weight9 + weight12)
                self.assertAlmostEqual(self.scores(shrinkage=shrinkage)[3], expected, places=6)
                self.assertAlmostEqual(self.scores(shrinkage=shrinkage)[4], target_mean + 1.5, places=6)
        self.assertNotAlmostEqual(self.scores()[3], self.scores(shrinkage=10)[3], places=4)

    def test_minimum_overlap_and_unavailable_scores(self):
        self.assertEqual(CONFIG["m1_min_overlap"], 2)
        scores = self.scores()
        self.assertTrue(np.isfinite(scores[4]))  # User 9 shares precisely two films.
        self.assertTrue(np.isnan(scores[6]))  # User 15 shares only one film.
        self.assertTrue(np.isnan(scores[7]))  # User 17 has no overlap.
        self.assertTrue(np.isnan(self.scores(user=17)).all())

    def test_target_user_is_excluded_from_neighbours(self):
        weight9 = 2 / math.sqrt(3 * 4)
        weight12 = 3 / math.sqrt(3 * 5)
        expected = 11 / 3 + (1.5 * weight9 - 2 * weight12) / (weight9 + weight12)
        self.assertAlmostEqual(self.scores()[0], expected, places=6)

    def test_tie_at_twentieth_neighbour_keeps_ascending_user_id(self):
        histories = {1: {0: 4, 1: 2}}
        for user in reversed(range(10, 31)):
            histories[user] = {0: 4, 1: 2, user - 8: 5}
        ratings = sparse_histories(histories, 23)
        scores = neighborhood_scores(ratings, fitting_model(ratings), 1, k=20, shrinkage=0)
        np.testing.assert_allclose(scores[2:22], [13 / 3] * 20, rtol=0, atol=1e-6)
        self.assertTrue(np.isnan(scores[22]))

    def ranking_fixture(self):
        items = np.arange(100, 166, 2)
        histories = {
            2: {0: 4, 1: 2, 2: 3},
            4: {0: 4, 1: 2, 31: 5, 32: 5},
            7: {column: 3 for column in range(3, 31)},
        }
        ratings = sparse_histories(histories, len(items))
        columns = evaluation.candidates(np.arange(len(items)), ratings[2].indices)
        keys = items[columns]
        popularity, tail = evaluation.catalogue_popularity(ratings.indices, items)
        scores = neighborhood_scores(ratings, fitting_model(ratings), 2, k=20, shrinkage=0)
        return ratings, items, columns, keys, popularity, tail, scores

    def test_common_candidates_top20_prefix_and_popularity_fallback(self):
        ratings, items, columns, keys, order, _, scores = self.ranking_fixture()
        self.assertEqual(keys.tolist(), items[3:].tolist())
        fitting_counts = np.bincount(ratings.indices, minlength=len(items))
        self.assertEqual(keys.tolist(), items[np.flatnonzero(fitting_counts[3:]) + 3].tolist())
        expected = [162, 164, *range(106, 142, 2)]
        batch_sizes = (1, 7, 2048)
        for size in batch_sizes:
            with self.subTest(size=size):
                actual, finite = evaluation.rank(keys, tiled(keys, columns, scores, size), order, k=20)
                self.assertEqual(actual, expected)
                self.assertEqual(finite, 2)
                top10, _ = evaluation.rank(keys, tiled(keys, columns, scores, size), order, k=10)
                self.assertEqual(top10, actual[:10])
                self.assertEqual(len(set(actual)), 20)
                self.assertTrue(set(actual).isdisjoint(items[ratings[2].indices]))

    def test_no_support_falls_back_and_short_catalogue_is_rejected(self):
        _, _, columns, keys, order, _, scores = self.ranking_fixture()
        no_support = np.full_like(scores, np.nan)
        actual, finite = evaluation.rank(keys, tiled(keys, columns, no_support, 7), order, k=20)
        self.assertEqual((actual, finite), (list(range(106, 146, 2)), 0))
        with self.assertRaises(ValueError):
            evaluation.rank(keys[:19], tiled(keys[:19], columns[:19], scores, 7), order, k=20)

    def test_validation_runner_uses_the_common_interface_and_diagnostics(self):
        ratings, items, _, _, order, tail, _ = self.ranking_fixture()
        data = (ratings, items, np.array([2]), np.array([2, 2]), np.array([162, 130]), {})
        result, per_user = validate_configuration(
            "M1", {"k": 20, "shrinkage": 0}, data, (order, tail, {2: {162, 130}})
        )
        self.assertEqual(result["settings"], {"k": 20, "shrinkage": 0})
        self.assertEqual(per_user[2], {"recall_at_10": 0.5, "precision_at_10": 0.1, "recall_at_20": 1.0})
        diag, = result["diagnostics"].values()
        self.assertEqual(diag["candidates"], 30)
        self.assertEqual(diag["finite"], 2)
        self.assertEqual((diag["fallback_slots_10"], diag["fallback_slots_20"]), (8, 18))


if __name__ == "__main__":
    unittest.main(verbosity=2)
