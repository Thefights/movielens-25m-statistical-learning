"""Independent synthetic checks for the frozen G05 M2 implementation."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix


for parent in Path(__file__).resolve().parents:
    for candidate in (parent, parent / "movielens-25m-statistical-learning"):
        if (candidate / "analysis/g05_recommender_evaluation/explicit_als.py").is_file():
            sys.path.insert(0, str(candidate))
            break
    else:
        continue
    break
else:
    raise FileNotFoundError("Place this test in or next to the shared MovieLens repository.")

from analysis.g05_recommender_evaluation import evaluation, explicit_als, validation_runner


# Approved before execution for this float64 fixture.
RTOL = 1e-10
ATOL = 1e-12
RESIDUAL_RTOL = 1e-10
PENALTY = 10.0


class FrozenM2Tests(unittest.TestCase):
    def test_observed_objective_and_both_fixed_lambda_block_updates(self):
        observed = [(0, 0, 4.), (0, 2, 2.), (0, 3, 5.),
                    (1, 0, 3.), (1, 1, 1.), (2, 0, 4.)]
        user_ids, item_ids, ratings = zip(*observed)
        rows = csr_matrix((ratings, (user_ids, item_ids)), shape=(3, 4))
        mean = sum(ratings) / len(ratings)
        users = np.array([[.5, 1., -.5], [-.25, .5, 1.], [.125, -1., .25]])
        items = np.array([[.25, .5, 1.], [.125, -.5, .25],
                          [-.5, 1., -.75], [.25, -1., .5]])

        predictions = {
            (u, i): mean + user[0] + item[0]
            + sum(p * q for p, q in zip(user[1:], item[1:]))
            for u, user in enumerate(users) for i, item in enumerate(items)
        }
        observed_loss = sum((r - predictions[u, i]) ** 2 for u, i, r in observed)
        bias_penalty = PENALTY * sum(row[0] ** 2 for block in (users, items) for row in block)
        factor_penalty = PENALTY * sum(value ** 2 for block in (users, items)
                                       for row in block for value in row[1:])
        expected_loss = observed_loss + bias_penalty + factor_penalty
        observed_pairs = {(u, i) for u, i, _ in observed}
        zero_filled_loss = expected_loss + sum(score ** 2 for pair, score in predictions.items()
                                               if pair not in observed_pairs)
        actual_loss = explicit_als.objective(rows, users, items, mean, PENALTY)
        np.testing.assert_allclose(actual_loss, expected_loss, rtol=RTOL, atol=ATOL)
        self.assertFalse(np.isclose(actual_loss, zero_filled_loss, rtol=RTOL, atol=ATOL))

        block_diagnostics = []
        for name, matrix, records, opposite, degrees in (
            ("user", rows, observed, items, (3, 2, 1)),
            ("item", rows.T.tocsr(), [(i, u, r) for u, i, r in observed], users, (3, 1, 1, 1)),
        ):
            with self.subTest(block=name):
                actual = explicit_als.update(matrix, opposite[:, 0], opposite[:, 1:], mean, PENALTY)
                max_error = max_residual = 0.0
                scaled_gaps = []
                for index, degree in enumerate(degrees):
                    observations = [(key, r) for entity, key, r in records if entity == index]
                    self.assertEqual(len(observations), degree)
                    design = np.array([[1., *opposite[key, 1:]] for key, _ in observations])
                    target = np.array([r - mean - opposite[key, 0] for key, r in observations])
                    identity = np.eye(design.shape[1])
                    augmented_target = np.r_[target, np.zeros(design.shape[1])]
                    expected = np.linalg.lstsq(np.vstack((design, np.sqrt(PENALTY) * identity)),
                                               augmented_target, rcond=None)[0]
                    np.testing.assert_allclose(actual[index], expected, rtol=RTOL, atol=ATOL)
                    residual = design.T @ (design @ actual[index] - target) + PENALTY * actual[index]
                    residual_norm = float(np.linalg.norm(residual, ord=np.inf))
                    residual_limit = RESIDUAL_RTOL * max(1., np.linalg.norm(design.T @ target, ord=np.inf))
                    self.assertLessEqual(residual_norm, residual_limit)
                    max_error = max(max_error, float(np.max(np.abs(actual[index] - expected))))
                    max_residual = max(max_residual, residual_norm)
                    if degree > 1:
                        scaled = np.linalg.lstsq(
                            np.vstack((design, np.sqrt(PENALTY * degree) * identity)),
                            augmented_target, rcond=None,
                        )[0]
                        self.assertFalse(np.allclose(actual[index], scaled, rtol=RTOL, atol=ATOL))
                        scaled_gaps.append(float(np.max(np.abs(expected - scaled))))
                block_diagnostics.append(f"{name}: max error={max_error:.3e}, "
                                         f"max residual={max_residual:.3e}, "
                                         f"min scaled gap={min(scaled_gaps):.3e}")
        print(f"\nfixture objective: expected={expected_loss:.12f}, actual={actual_loss:.12f}, "
              f"abs error={abs(actual_loss - expected_loss):.3e}, zero-filled={zero_filled_loss:.12f}, "
              f"observed/bias/factor={observed_loss:.12f}/{bias_penalty:.12f}/{factor_penalty:.12f}")
        print(" | ".join(block_diagnostics))

    def test_m2_movie_id_score_alignment_and_fixed_top_k(self):
        unseen_ids = list(range(11, 232, 11))
        raw_ids = np.array([121, 997, *reversed([key for key in unseen_ids if key != 121])])
        expected_scores = {key: 19. - key // 11 for key in unseen_ids}
        expected_scores.update({121: 9., 997: 36.})
        expected_top10 = list(range(11, 111, 11))
        expected_top20 = list(range(11, 221, 11))

        raw_parameters = []
        for key in raw_ids:
            step = 10 if key == 121 else key // 11
            raw_parameters.append((32., 2., 2.) if key == 997 else (16. - 2 * step, 2. * step, 2.))
        raw_parameters = np.array(raw_parameters)
        order = np.argsort(raw_ids)
        catalogue = raw_ids[order]
        item_parameters = raw_parameters[order]
        self.assertFalse(np.array_equal(raw_ids, catalogue))
        original_parameters = dict(zip(raw_ids, raw_parameters))
        for key, parameters in zip(catalogue, item_parameters):
            np.testing.assert_array_equal(parameters, original_parameters[key])

        raw_rows = csr_matrix(([5.] + [3.] * len(unseen_ids),
                               ([0] + [1] * len(unseen_ids),
                                np.r_[np.flatnonzero(raw_ids == 997), np.flatnonzero(raw_ids != 997)])),
                              shape=(2, len(raw_ids)))
        fitting = raw_rows[:, order].tocsr()
        fitting.sort_indices()
        np.testing.assert_array_equal(catalogue[fitting[0].indices], [997])
        np.testing.assert_array_equal(catalogue[fitting[1].indices], unseen_ids)
        users = np.array([[.5, .5, .25], [0., 0., 0.]])
        cohort = np.array([0])
        positives = {0: {11}}
        popularity, tail = evaluation.catalogue_popularity(fitting.indices, catalogue)
        settings = {"rank": 2, "penalty": PENALTY}
        observed_scores = {}
        production_tiled = validation_runner.tiled

        def capture_scores(keys, columns, values, width):
            observed_scores.update(zip(catalogue, values))
            np.testing.assert_array_equal(keys, catalogue[columns])
            return production_tiled(keys, columns, values, width)

        data = (fitting, catalogue, cohort, cohort, np.array([11]), None)
        support = (popularity, tail, positives)
        with (patch.object(validation_runner, "fit", return_value=(users, item_parameters, 2., [])) as fit,
              patch.object(validation_runner, "tiled", side_effect=capture_scores),
              patch.object(validation_runner.ev, "relevance_metrics",
                           wraps=evaluation.relevance_metrics) as relevance):
            summary, _ = validation_runner.validate_configuration("M2", settings, data, support)
        fit.assert_called_once_with(fitting, **settings, seed=20261122)
        self.assertEqual(observed_scores, expected_scores)
        self.assertEqual(max(observed_scores, key=observed_scores.get), 997)
        relevance.assert_called_once()
        top20, keys, _ = relevance.call_args.args
        self.assertEqual(top20, expected_top20)
        np.testing.assert_array_equal(keys, unseen_ids)
        self.assertNotIn(997, top20)
        scores = np.array([observed_scores[key] for key in keys])
        top10, finite = evaluation.rank(keys, [(keys, scores)], popularity, k=10)
        self.assertEqual(finite, 21)
        self.assertEqual(top10, expected_top10)
        self.assertEqual(top20[:10], top10)
        self.assertEqual(observed_scores[110], observed_scores[121])
        self.assertEqual(summary["diagnostics"][validation_runner.band(1)]["fallback_slots_20"], 0)
        with self.assertRaisesRegex(ValueError, "Candidate keys must be sorted and unique"):
            evaluation.rank(keys[::-1], [(keys[::-1], scores[::-1])], popularity)
        with self.assertRaisesRegex(ValueError, "ordered common candidate universe"):
            evaluation.rank(keys, [(keys[::-1], scores[::-1])], popularity)
        print(f"\nfixture ranking: {finite} finite candidates, tie={observed_scores[110]:g}, "
              f"excluded 997 score={observed_scores[997]:g}, Top-20={top20}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
