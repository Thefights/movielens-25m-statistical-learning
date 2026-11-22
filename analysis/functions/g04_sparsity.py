"""Measure matrix occupancy without materializing a user–movie matrix."""
from fractions import Fraction

import pandas as pd


def count_matrix_keys(ratings_path, movies_path, *, chunk_rows=500_000):
    catalogue = pd.read_csv(movies_path, usecols=["movieId"], dtype={"movieId": "int64"})["movieId"]
    if catalogue.duplicated().any() or not catalogue.gt(0).all():
        raise ValueError("Catalogue movie IDs must be unique positive integers")
    catalogue_ids = set(catalogue)
    users, movies = set(), set()
    total = repeats = 0
    previous = None
    for chunk in pd.read_csv(
        ratings_path, usecols=["userId", "movieId"], dtype={"userId": "int64", "movieId": "int64"},
        chunksize=chunk_rows, skip_blank_lines=False,
    ):
        if chunk.empty:
            continue
        u, m = chunk["userId"].to_numpy(), chunk["movieId"].to_numpy()
        if not (u > 0).all() or not (m > 0).all():
            raise ValueError("Rating keys must be positive integers")
        first = (int(u[0]), int(m[0]))
        same_user = u[1:] == u[:-1]
        if (previous is not None and first < previous) or (
            (u[1:] < u[:-1]) | (same_user & (m[1:] < m[:-1]))
        ).any():
            raise ValueError("Ratings must be sorted by (userId, movieId) to check pair uniqueness")
        repeats += int((same_user & (m[1:] == m[:-1])).sum()) + int(first == previous)
        previous = (int(u[-1]), int(m[-1]))
        users.update(chunk["userId"].unique())
        movies.update(chunk["movieId"].unique())
        total += len(chunk)
    if repeats:
        raise ValueError(f"{repeats:,} duplicate user–movie pair rows beyond first occurrences")
    if not total:
        raise ValueError("No observed user–movie pairs")
    if movies - catalogue_ids:
        raise ValueError(f"{len(movies - catalogue_ids):,} rated movie IDs are absent from the catalogue")
    return dict(users=len(users), rated_movies=len(movies), catalogue_movies=len(catalogue_ids),
                ratings=total, unique_pairs=total-repeats, duplicate_pair_rows=repeats)


def matrix_sparsity(counts):
    """Compute the two populations using integer cell counts and exact fractions."""
    occupied = counts["unique_pairs"]
    if counts["duplicate_pair_rows"] or occupied != counts["ratings"]:
        raise ValueError("Resolve duplicate user–movie pairs before calculating occupancy")
    rows = []
    for label, movie_count in (("Rated movies", counts["rated_movies"]),
                               ("Full catalogue", counts["catalogue_movies"])):
        possible = counts["users"] * movie_count
        if not 0 < occupied <= possible:
            raise ValueError(f"Invalid matrix cell counts for {label}")
        missing = possible - occupied
        rows.append({"matrix": label, "users": counts["users"], "movies": movie_count,
                     "possible_cells": possible, "observed_cells": occupied, "unobserved_cells": missing,
                     "density_pct": float(100 * Fraction(occupied, possible)),
                     "sparsity_pct": float(100 * Fraction(missing, possible))})
    return pd.DataFrame(rows)
