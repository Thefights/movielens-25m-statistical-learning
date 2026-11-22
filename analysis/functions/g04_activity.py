"""Compact E01 and E02 summaries for the shared EDA notebook."""

from collections import Counter

import numpy as np
import pandas as pd


def summarize_ratings(path, *, expected_ratings, expected_users, chunk_rows=500_000):
    """Count scores and user histories in a single full-data pass over G03."""
    scores, users = Counter(), Counter()
    levels = {half_stars / 2 for half_stars in range(1, 11)}
    for chunk in pd.read_csv(
        path, usecols=["userId", "rating"], dtype={"userId": "int64", "rating": "float64"},
        chunksize=chunk_rows, skip_blank_lines=False,
    ):
        if not chunk["rating"].isin(levels).all() or not chunk["userId"].gt(0).all():
            raise ValueError("G03 contains an invalid rating or user ID")
        scores.update(chunk["rating"].value_counts().to_dict())
        users.update(chunk["userId"].value_counts().to_dict())
    if sum(scores.values()) != expected_ratings or sum(users.values()) != expected_ratings:
        raise ValueError("Rating counts do not reconcile with G03")
    if len(users) != expected_users:
        raise ValueError("Distinct user count does not reconcile with G03")

    distribution = pd.DataFrame(
        [(score, count, 100 * count / expected_ratings) for score, count in sorted(scores.items())],
        columns=["rating", "count", "percentage"],
    )
    # Rank by count, then user ID for reproducible ties at the top-group boundary.
    ranked = sorted(users.items(), key=lambda item: (-item[1], item[0]))
    counts = pd.Series([count for _, count in ranked], dtype="int64")
    summary = counts.describe(percentiles=[.10, .25, .50, .75, .90, .95, .99])
    summary.loc["std"] = counts.std(ddof=0)
    top_size = (len(counts) + 9) // 10
    return distribution, summary, 100 * counts.iloc[:top_size].sum() / expected_ratings, counts


def rating_score_figure(distribution):
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    bars = ax.bar(distribution.rating, distribution.percentage, width=.36, color="#28698a")
    ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=8)
    ax.set(title=f"Rating scores · {distribution['count'].sum():,} ratings",
           xlabel="Rating score (stars)", ylabel="Share of all ratings (%)",
           xticks=distribution.rating, ylim=(0, distribution.percentage.max() * 1.2))
    return fig


def user_activity_figure(counts):
    from matplotlib import pyplot as plt

    edges = 2 ** np.arange(int(counts.min()).bit_length() - 1, int(counts.max()).bit_length() + 1)
    bins, _ = np.histogram(counts, bins=edges)
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    ax.bar(edges[:-1], 100 * bins / len(counts), width=np.diff(edges), align="edge",
           color="#28698a", edgecolor="white")
    ax.set(xscale="log", xlim=(edges[0], edges[-1]), ylim=(0, None),
           title=f"Ratings per user · {len(counts):,} users",
           xlabel="Ratings per user (log scale; bin edges double)", ylabel="Share of users per bin (%)")
    return fig
