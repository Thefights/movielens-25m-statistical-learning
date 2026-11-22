"""Movie popularity summaries for G04 E03."""
from collections import Counter

import numpy as np
import pandas as pd


def count_movies(ratings_path, movies_path, chunk_rows=500_000):
    """Return movie-key frequencies and the catalogue, with memory bounded by chunks."""
    catalogue = pd.read_csv(movies_path, usecols=["movieId"], dtype={"movieId": "int64"})["movieId"]
    if not catalogue.gt(0).all() or catalogue.duplicated().any():
        raise ValueError("Catalogue movie IDs must be positive and unique")
    counts = Counter()
    for chunk in pd.read_csv(
        ratings_path, usecols=["movieId"], dtype={"movieId": "int64"},
        chunksize=chunk_rows, skip_blank_lines=False,
    ):
        counts.update(chunk["movieId"].value_counts().to_dict())
    return counts, set(catalogue)


def summarize_popularity(counts, catalogue, *, expected):
    """Return population statistics, head and tail tables, and descending rated counts."""
    unknown = counts.keys() - catalogue
    if unknown:
        raise ValueError(f"{len(unknown)} rated movie IDs are absent from the catalogue")
    if not counts or any(type(count) is not int or count <= 0 for count in counts.values()):
        raise ValueError("Rated movie counts must be positive integers")

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    rated = pd.Series(dict(ranked), dtype="int64")
    total, n_rated, n_catalogue = int(rated.sum()), len(rated), len(catalogue)
    zero = n_catalogue - n_rated
    observed = dict(ratings=total, rated_movies=n_rated, catalogue_movies=n_catalogue, unrated_movies=zero)
    if observed != expected:
        raise ValueError(f"MovieLens reference mismatch: observed {observed}, expected {expected}")

    # Append zero-count movies to distinguish catalogue and rated-movie denominators.
    full = pd.concat([rated, pd.Series(np.zeros(zero, dtype="int64"))], ignore_index=True)
    statistics = pd.DataFrame(
        {"Rated movies": rated.describe(percentiles=[.5, .90, .95, .99]),
         "Full catalogue": full.describe(percentiles=[.5, .90, .95, .99])}
    ).drop(index="std").rename(index={"count": "movies", "50%": "median"})

    def record(group, selection, population):
        movie_count, rating_count = len(selection), int(selection.sum())
        return group, movie_count, population, 100 * movie_count / population, rating_count, 100 * rating_count / total

    columns = ["group", "movies", "movie_denominator", "movie_share_pct", "ratings", "rating_share_pct"]
    head_sizes = {pct: (pct * n_rated + 99) // 100 for pct in (1, 5, 10, 20)}
    head = pd.DataFrame(
        [record(f"Top {pct}%", rated.iloc[:size], n_rated) for pct, size in head_sizes.items()],
        columns=columns,
    )
    tail = pd.DataFrame(
        [record("Bottom 80% of rated movies", rated.iloc[head_sizes[20]:], n_rated)]
        + [record(f"Rated movies with ≤{limit} ratings", rated[rated.le(limit)], n_rated)
           for limit in (5, 10, 20, 50)]
        + [record("Unrated catalogue movies", full.iloc[n_rated:], n_catalogue)],
        columns=columns,
    )
    return statistics, head, tail, rated


def popularity_figures(rated, catalogue_size):
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    n, total = len(rated), int(rated.sum())
    footer = f"MovieLens 25M G03 · {n:,} rated movies · {total:,} ratings"
    fig_hist, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    edges = 2 ** np.arange(int(rated.max()).bit_length() + 1)
    frequencies, _ = np.histogram(rated, bins=edges)
    ax.bar(edges[:-1], frequencies * (100 / n), width=np.diff(edges), align="edge",
           color="#28698a", edgecolor="white")
    ax.set(xscale="log", xlim=(edges[0], edges[-1]), ylim=(0, None),
           xlabel="Ratings per movie (log scale)",
           ylabel="Share of rated movies per bin (%)")
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    fig_hist.suptitle("Ratings per movie", fontsize=13)
    ax.set_title(f"{footer}\n{catalogue_size - n:,} unrated catalogue movies excluded from log bins", fontsize=8)

    fig_curve, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    x = np.linspace(0, 100, n + 1)
    y = np.r_[0, rated.cumsum()] * (100 / total)
    ax.plot(x, y, color="#28698a", lw=2, label="Observed")
    ax.plot([0, 100], [0, 100], "--", color="#68737c", label="Equal rating counts")
    ax.set(xlim=(0, 100), ylim=(0, 100), xlabel="Cumulative share of rated movies (%)",
           ylabel="Cumulative share of all ratings (%)")
    fig_curve.suptitle("Popularity concentration", fontsize=13)
    ax.set_title(footer, fontsize=8)
    ax.legend(frameon=False, loc="lower right")
    ax.grid(alpha=.2)
    return fig_hist, fig_curve
