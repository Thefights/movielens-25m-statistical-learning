"""Observed-only bias-aware ALS with a fixed ten-sweep policy."""
import numpy as np

MAX_SWEEPS = 10
RELATIVE_OBJECTIVE_SLACK = 1e-10
def update(rows, other_bias, other_factors, mean, penalty):
    """Solve exact ridge blocks for [bias, factor] with constant lambda."""
    rank = other_factors.shape[1]
    result = np.zeros((rows.shape[0], rank + 1))
    diagonal = np.arange(rank + 1)
    for row in np.flatnonzero(np.diff(rows.indptr)):
        start, end = rows.indptr[row:row + 2]
        keys = rows.indices[start:end]
        design = np.ones((len(keys), rank + 1))
        design[:, 1:] = other_factors[keys]
        target = rows.data[start:end] - mean - other_bias[keys]
        gram = design.T @ design
        gram[diagonal, diagonal] += penalty
        result[row] = np.linalg.solve(gram, design.T @ target)
    return result


def objective(rows, users, movies, mean, penalty):
    loss = penalty * (np.square(users).sum() + np.square(movies).sum())
    for start in range(0, rows.shape[0], 1024):
        end = min(start + 1024, rows.shape[0])
        left, right = rows.indptr[start], rows.indptr[end]
        u = np.repeat(np.arange(start, end), np.diff(rows.indptr[start:end + 1]))
        i = rows.indices[left:right]
        estimates = mean + users[u, 0] + movies[i, 0]
        estimates += np.einsum("ij,ij->i", users[u, 1:], movies[i, 1:])
        loss += np.square(rows.data[left:right] - estimates).sum()
    return float(loss)



def check_objective(previous, current):
    if not np.isfinite(current) or current > previous + RELATIVE_OBJECTIVE_SLACK * max(1., abs(previous)):
        raise FloatingPointError("Nonfinite or increasing ALS objective")


def fit(rows, rank, penalty, seed):
    """Return user and item bias/factors, fixed mean, and objective history."""
    if (rank < 1 or not np.isfinite(penalty) or penalty <= 0 or not rows.nnz
            or not rows.has_canonical_format or not np.isfinite(rows.data).all()
            or np.any((rows.data < .5) | (rows.data > 5) | (rows.data * 2 != np.rint(rows.data * 2)))):
        raise ValueError("Invalid observed ratings or ALS parameters")
    items = rows.T.tocsr()
    mean = float(rows.data.mean(dtype=np.float64))
    users = np.zeros((rows.shape[0], rank + 1))
    movies = np.zeros((rows.shape[1], rank + 1))
    movies[:, 1:] = np.random.default_rng(seed).normal(0, .01, movies[:, 1:].shape)
    history = [objective(rows, users, movies, mean, penalty)]
    check_objective(history[0], history[0])
    for _ in range(MAX_SWEEPS):
        users = update(rows, movies[:, 0], movies[:, 1:], mean, penalty)
        current = objective(rows, users, movies, mean, penalty)
        check_objective(history[-1], current)
        history.append(current)
        movies = update(items, users[:, 0], users[:, 1:], mean, penalty)
        current = objective(rows, users, movies, mean, penalty)
        check_objective(history[-1], current)
        history.append(current)
    return users, movies, mean, history
