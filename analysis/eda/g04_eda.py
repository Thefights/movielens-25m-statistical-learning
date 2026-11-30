"""
MovieLens 25M — G04 Reproducible EDA from the G03 snapshot.

Required input files
    manifest.json
    ratings.csv.gz
    movies.csv.gz

Generated outputs
    MovieLens_25M_EDA.pdf
    01_ratings.png
    02_users.png
    03_movies.png
    04_sparsity.png
    05_time.png
    findings.md
    rating_counts.csv
    ratings_per_user.csv
    ratings_per_movie.csv
    annual_counts.csv
    matrix_counts.csv
    reproducibility.json

Usage
    python movielens_25m_eda.py --data-dir "./data/processed/g03"

Optional output directory
    python movielens_25m_eda.py \
        --data-dir "./data/processed/g03" \
        --out-dir "./eda_output"
"""

import argparse
import gzip
import hashlib
import json
import math
import platform
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import PercentFormatter, StrMethodFormatter
import numpy as np
import pandas as pd


SOURCE_URL = "https://grouplens.org/datasets/movielens/25m/"

BLUE = "#186887"
TEAL = "#008A7E"
INK = "#142C3D"

RATING_LEVELS = np.arange(0.5, 5.5, 0.5)


def file_sha256(path):
    """Calculate SHA-256 of the stored file bytes."""

    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def canonical_csv_sha256(path):
    """Calculate SHA-256 of the CSV bytes after gzip decompression."""

    digest = hashlib.sha256()

    with gzip.open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def read_data(data_dir):
    """Read ratings first and validate the two EDA inputs against G03."""

    manifest_path = data_dir / "manifest.json"

    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"Cannot find the G03 manifest: {manifest_path}"
        )

    with manifest_path.open("r", encoding="utf-8-sig") as stream:
        manifest = json.load(stream)

    configuration = manifest["configuration"]
    loaded = {}
    validation = {}

    for table_name in ("ratings.csv", "movies.csv"):
        table = manifest["tables"][table_name]
        expected = configuration["tables"][table_name]

        path = (data_dir / table["file"]).resolve()

        if not path.is_relative_to(data_dir.resolve()):
            raise ValueError(
                f"Manifest file path is outside the input directory: {path}"
            )

        if not path.is_file():
            raise FileNotFoundError(f"Cannot find {path}")

        print(f"Verifying CSV content: {path.name}...", flush=True)

        canonical_hash = canonical_csv_sha256(path)

        expected_hashes = {
            table["canonical_sha256"],
            table["input_sha256"],
            expected["sha256"],
        }

        if expected_hashes != {canonical_hash}:
            raise ValueError(
                f"Canonical SHA-256 mismatch for {path.name}.\n"
                f"Actual: {canonical_hash}\n"
                f"Manifest: {table['canonical_sha256']}\n"
                f"Configuration: {expected['sha256']}"
            )

        compressed_hash = file_sha256(path)

        print(f"Reading {path.name}...", flush=True)

        frame = pd.read_csv(
            path,
            compression="gzip",
            dtype=table["schema"],
        )

        if list(frame.columns) != list(table["schema"]):
            raise ValueError(
                f"Unexpected columns or column order in {path.name}.\n"
                f"Actual: {list(frame.columns)}\n"
                f"Expected: {list(table['schema'])}"
            )

        expected_rows = {
            table["input_rows"],
            table["output_rows"],
            expected["rows"],
        }

        if expected_rows != {len(frame)}:
            raise ValueError(
                f"Row count mismatch for {path.name}.\n"
                f"Actual: {len(frame):,}\n"
                f"Manifest output: {table['output_rows']:,}\n"
                f"Configuration: {expected['rows']:,}"
            )

        for column, expected_count in table[
            "distinct_order_columns"
        ].items():
            actual_count = int(frame[column].nunique())

            if actual_count != expected_count:
                raise ValueError(
                    f"Distinct count mismatch for "
                    f"{table_name}.{column}: "
                    f"{actual_count:,} versus {expected_count:,}"
                )

        order_columns = table["order"]

        if order_columns != expected["order"]:
            raise ValueError(
                f"Inconsistent order configuration for {table_name}."
            )

        if frame[order_columns].isna().any().any():
            raise ValueError(
                f"Missing values in order columns for {table_name}."
            )

        if expected["unique_order_key"]:
            if frame.duplicated(order_columns).any():
                raise ValueError(
                    f"Duplicate keys in {table_name}: {order_columns}"
                )

        order_index = pd.MultiIndex.from_frame(frame[order_columns])

        if not order_index.is_monotonic_increasing:
            raise ValueError(
                f"Rows in {table_name} do not follow "
                f"the declared order: {order_columns}"
            )

        del order_index

        validation[table_name] = {
            "file": table["file"],
            "rows": len(frame),
            "canonical_sha256": canonical_hash,
            "canonical_sha256_matches": True,
            "compressed_sha256": compressed_hash,
            "manifest_compressed_sha256": table["output_sha256"],
            "compressed_sha256_matches_manifest": (
                compressed_hash == table["output_sha256"]
            ),
            "column_order_matches": True,
            "declared_row_order_matches": True,
            "distinct_counts_match": True,
        }

        loaded[table_name] = frame

        print(
            f"Validated {path.name}: {len(frame):,} rows; "
            "canonical SHA-256 matched.",
            flush=True,
        )

        if compressed_hash != table["output_sha256"]:
            print(
                "Compressed-file SHA-256 differs from the shared build. "
                "Decompressed CSV content matches.",
                flush=True,
            )

    ratings = loaded["ratings.csv"]
    movies = loaded["movies.csv"]

    if ratings.isna().any().any():
        raise ValueError("Ratings contain missing values.")

    if not ratings["rating"].isin(RATING_LEVELS).all():
        raise ValueError(
            "Ratings must range from 0.5 to 5.0 "
            "in half-star increments."
        )

    if not ratings["movieId"].isin(movies["movieId"]).all():
        raise ValueError(
            "Some rated movie IDs are missing from the movie catalogue."
        )

    timestamp_valid = (
        ratings["timestamp"].ge(
            configuration["rating_timestamp_min_inclusive"]
        )
        & ratings["timestamp"].lt(
            configuration["rating_timestamp_max_exclusive"]
        )
    )

    if not timestamp_valid.all():
        raise ValueError(
            "Some timestamps fall outside the configured G03 range."
        )

    if (
        ratings["userId"].nunique()
        != configuration["distinct_rating_users"]
        or ratings["movieId"].nunique()
        != configuration["distinct_rated_movies"]
    ):
        raise ValueError(
            "Distinct user or rated-movie counts "
            "do not match the G03 configuration."
        )

    input_metadata = {
        "snapshot": configuration["snapshot"],
        "transformation": manifest["transformation"],
        "manifest_sha256": file_sha256(manifest_path),
        "configuration_sha256_declared": (
            manifest["configuration_sha256"]
        ),
        "configuration_sha256_note": (
            "Recorded from the supplied manifest. Configuration hash "
            "verification requires the builder's JSON serialization rule."
        ),
        "validated_tables": validation,
        "validation_scope": [
            "ratings.csv",
            "movies.csv",
        ],
    }

    return ratings, movies, input_metadata


def calculate_statistics(ratings, movies):
    """Calculate the evidence used in the five EDA findings."""

    n_ratings = len(ratings)

    rating_counts = (
        ratings["rating"]
        .value_counts()
        .reindex(RATING_LEVELS, fill_value=0)
        .sort_index()
    )

    user_counts = ratings.groupby("userId").size()

    movie_counts = (
        ratings.groupby("movieId")
        .size()
        .rename("rating_count")
        .reset_index()
        .sort_values(
            ["rating_count", "movieId"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )

    n_users = len(user_counts)
    n_rated_movies = len(movie_counts)
    n_catalogue_movies = len(movies)

    # The top decile uses movies with at least one recorded rating.
    top_movie_count = math.ceil(n_rated_movies * 0.10)

    top_rating_count = int(
        movie_counts["rating_count"].head(top_movie_count).sum()
    )

    # Unique user–movie pairs were checked during input validation.
    possible_pairs = n_users * n_catalogue_movies
    density = n_ratings / possible_pairs

    dates = pd.to_datetime(
        ratings["timestamp"],
        unit="s",
        utc=True,
    )

    first_timestamp = dates.min()
    last_timestamp = dates.max()

    annual_counts = dates.dt.year.value_counts().sort_index()

    annual_counts = annual_counts.reindex(
        range(first_timestamp.year, last_timestamp.year + 1),
        fill_value=0,
    )

    interior_years = annual_counts.iloc[1:-1]

    if interior_years.empty:
        raise ValueError(
            "At least one interior calendar year is required."
        )

    peak_year = int(interior_years.idxmax())

    user_quantiles = user_counts.quantile(
        [0.25, 0.50, 0.75, 0.90],
        interpolation="linear",
    )

    return {
        "n_ratings": n_ratings,
        "n_users": n_users,
        "n_rated_movies": n_rated_movies,
        "n_catalogue_movies": n_catalogue_movies,
        "n_unrated_movies": n_catalogue_movies - n_rated_movies,
        "rating_counts": rating_counts,
        "user_counts": user_counts,
        "movie_counts": movie_counts,
        "top_movie_count": top_movie_count,
        "top_rating_count": top_rating_count,
        "possible_pairs": possible_pairs,
        "density": density,
        "sparsity": 1 - density,
        "annual_counts": annual_counts,
        "first_timestamp": first_timestamp,
        "last_timestamp": last_timestamp,
        "peak_year": peak_year,
        "user_quantiles": user_quantiles,
    }


def create_findings(stats):
    """Generate English findings from the calculated values."""

    n = stats["n_ratings"]
    rating_counts = stats["rating_counts"]
    quantiles = stats["user_quantiles"]

    high_count = int(rating_counts.loc[4.0:].sum())
    modal_rating = float(rating_counts.idxmax())
    modal_count = int(rating_counts.loc[modal_rating])

    peak_year = stats["peak_year"]
    peak_count = int(stats["annual_counts"].loc[peak_year])

    return [
        {
            "topic": "Ratings",
            "title": "High ratings account for about half of all observations",
            "evidence": (
                f"{high_count:,} of {n:,} ratings "
                f"({high_count / n:.2%}) were at least 4 stars. "
                f"The most frequent score was {modal_rating:g} stars "
                f"({modal_count:,} ratings, {modal_count / n:.2%})."
            ),
            "interpretation": (
                "A 4-star relevance threshold would label this share "
                "of the recorded ratings as positive."
            ),
        },
        {
            "topic": "Users",
            "title": "Users have very different amounts of rating history",
            "evidence": (
                f"Across {stats['n_users']:,} users, the median was "
                f"{quantiles.loc[0.50]:,.0f} ratings per user. "
                f"The middle 50% had {quantiles.loc[0.25]:,.0f}"
                f"–{quantiles.loc[0.75]:,.0f} ratings, "
                f"and the 90th percentile was {quantiles.loc[0.90]:,.0f}."
            ),
            "interpretation": (
                "A typical user's history is much shorter than "
                "the history of a highly active user."
            ),
        },
        {
            "topic": "Movies",
            "title": "Rating activity is concentrated on popular movies",
            "evidence": (
                f"The {stats['top_movie_count']:,} most-rated movies "
                f"out of {stats['n_rated_movies']:,} movies with ratings "
                f"received {stats['top_rating_count']:,} ratings "
                f"({stats['top_rating_count'] / n:.2%} of the total)."
            ),
            "interpretation": (
                "Popularity is measured by rating count. For later "
                "model evaluation, define popularity using training data."
            ),
        },
        {
            "topic": "Sparsity",
            "title": "Almost every user–movie pair has no recorded rating",
            "evidence": (
                f"Only {n:,} of {stats['possible_pairs']:,} possible "
                f"user–movie pairs were observed "
                f"({stats['density']:.4%}). "
                f"The matrix was {stats['sparsity']:.4%} sparse, "
                f"using all {stats['n_catalogue_movies']:,} catalogue "
                f"movies, including {stats['n_unrated_movies']:,} "
                "with zero ratings."
            ),
            "interpretation": (
                "An empty cell means the dataset contains "
                "no rating for that pair."
            ),
        },
        {
            "topic": "Time",
            "title": "Annual rating activity varies across the observation window",
            "evidence": (
                f"Ratings span "
                f"{stats['first_timestamp']:%d %b %Y} to "
                f"{stats['last_timestamp']:%d %b %Y} (UTC). "
                f"Among the interior calendar years, {peak_year} "
                f"had the highest count ({peak_count:,}, "
                f"or {peak_count / n:.2%} of all ratings)."
            ),
            "interpretation": (
                "The first and last calendar years are boundary years. "
                "Use rating timestamps for chronological evaluation."
            ),
        },
    ]


def create_figures(stats, findings, out_dir):
    """Save five PNG figures and a five-page PDF."""

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "text.color": INK,
            "axes.labelcolor": INK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#B3C2CE",
            "figure.facecolor": "#F5F8FA",
            "axes.formatter.useoffset": False,
        }
    )

    n = stats["n_ratings"]

    with PdfPages(
        out_dir / "MovieLens_25M_EDA.pdf",
        metadata={"Title": "MovieLens 25M — G04 EDA"},
    ) as pdf:
        for index, finding in enumerate(findings, start=1):
            fig = plt.figure(figsize=(11.7, 7.4))

            fig.text(
                0.085,
                0.932,
                f"MOVIELENS 25M  /  {finding['topic'].upper()}",
                color=TEAL,
                weight="bold",
            )

            fig.text(
                0.085,
                0.865,
                finding["title"],
                fontsize=21,
                weight="bold",
            )

            ax = fig.add_axes([0.125, 0.32, 0.79, 0.46])
            ax.set_axisbelow(True)
            ax.grid(axis="y", color="#E0E8EC")

            if finding["topic"] == "Ratings":
                counts = stats["rating_counts"]

                ax.bar(
                    counts.index,
                    counts / n,
                    width=0.37,
                    color=[
                        TEAL if rating >= 4 else BLUE
                        for rating in counts.index
                    ],
                )

                ax.set(
                    xticks=RATING_LEVELS,
                    xlabel="Rating (stars)",
                    ylabel="Share of ratings",
                )

                ax.yaxis.set_major_formatter(
                    PercentFormatter(1, decimals=0)
                )

            elif finding["topic"] == "Users":
                counts = np.sort(stats["user_counts"].to_numpy())
                shares = np.arange(1, len(counts) + 1) / len(counts)
                median = stats["user_quantiles"].loc[0.50]

                ax.step(
                    counts,
                    shares,
                    where="post",
                    color=BLUE,
                    linewidth=2.4,
                )

                ax.axvline(
                    median,
                    color=TEAL,
                    linestyle="--",
                    label=f"Median = {median:,.0f}",
                )

                ax.set(
                    xscale="log",
                    ylim=(0, 1.02),
                    xlabel="Ratings per user (log scale)",
                    ylabel="Cumulative share of users",
                )

                ax.yaxis.set_major_formatter(
                    PercentFormatter(1, decimals=0)
                )

                ax.legend(frameon=False, loc="lower right")

            elif finding["topic"] == "Movies":
                counts = stats["movie_counts"]["rating_count"]
                top_k = stats["top_movie_count"]

                x = np.arange(len(counts) + 1) / len(counts)
                y = np.r_[0, counts.cumsum().to_numpy()] / n

                ax.plot(
                    x,
                    y,
                    color=BLUE,
                    linewidth=2.4,
                    label="Observed",
                )

                ax.plot(
                    [0, 1],
                    [0, 1],
                    linestyle="--",
                    color="#7D8B97",
                    label="Equal share",
                )

                ax.scatter(
                    x[top_k],
                    y[top_k],
                    color=TEAL,
                    zorder=3,
                )

                ax.annotate(
                    f"Top 10% account for {y[top_k]:.1%}",
                    (x[top_k], y[top_k]),
                    xytext=(27, -15),
                    textcoords="offset points",
                )

                ax.set(
                    xlim=(0, 1),
                    ylim=(0, 1.04),
                    xlabel=(
                        "Cumulative share of rated movies, "
                        "most-rated first"
                    ),
                    ylabel="Cumulative share of ratings",
                )

                ax.xaxis.set_major_formatter(
                    PercentFormatter(1, decimals=0)
                )
                ax.yaxis.set_major_formatter(
                    PercentFormatter(1, decimals=0)
                )

                ax.legend(frameon=False, loc="lower right")

            elif finding["topic"] == "Sparsity":
                possible = stats["possible_pairs"]
                labels = ["Observed", "Unobserved"]
                counts = [n, possible - n]

                ax.bar(
                    labels,
                    counts,
                    color=[TEAL, BLUE],
                    width=0.47,
                )

                ax.set(
                    yscale="log",
                    ylim=(1e6, 4e10),
                    ylabel="User–movie pairs (log scale)",
                )

                for label, count in zip(labels, counts):
                    ax.annotate(
                        f"{count:,}  ({count / possible:.4%})",
                        (label, count),
                        xytext=(0, 7),
                        textcoords="offset points",
                        ha="center",
                    )

            else:
                annual = stats["annual_counts"]
                peak_year = stats["peak_year"]

                boundary_years = {
                    stats["first_timestamp"].year,
                    stats["last_timestamp"].year,
                }

                colors = []

                for year in annual.index:
                    if year == peak_year:
                        colors.append(TEAL)
                    elif year in boundary_years:
                        colors.append("#9AB4C2")
                    else:
                        colors.append(BLUE)

                ax.bar(
                    annual.index,
                    annual.to_numpy(),
                    color=colors,
                )

                ax.set(
                    xticks=np.arange(
                        annual.index.min(),
                        annual.index.max() + 1,
                        2,
                    ),
                    xlabel="Calendar year (UTC)",
                    ylabel="Number of ratings",
                )

                ax.yaxis.set_major_formatter(
                    StrMethodFormatter("{x:,.0f}")
                )

                ax.tick_params(axis="x", labelsize=9)
                ax.set_ylim(0, annual.max() * 1.14)

                ax.annotate(
                    f"{peak_year}: {annual.loc[peak_year]:,}",
                    (peak_year, annual.loc[peak_year]),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                )

            fig.text(
                0.085,
                0.211,
                textwrap.fill(finding["evidence"], width=110),
                va="top",
                fontsize=11,
                weight="bold",
                linespacing=1.4,
            )

            fig.text(
                0.085,
                0.119,
                textwrap.fill(
                    finding["interpretation"],
                    width=120,
                ),
                va="top",
                fontsize=10,
            )

            fig.text(
                0.085,
                0.042,
                "Source  GroupLens MovieLens 25M  |  G03 snapshot",
                color="#496475",
                fontsize=9,
                url=SOURCE_URL,
            )

            fig.text(
                0.91,
                0.042,
                f"{index} / 5",
                ha="right",
                color="#496475",
                fontsize=9,
            )

            fig.savefig(
                out_dir / f"{index:02d}_{finding['topic'].lower()}.png",
                dpi=180,
            )

            pdf.savefig(fig)
            plt.close(fig)


def save_evidence_tables(stats, movies, out_dir):
    """Export and reconcile the evidence underlying the five figures."""

    rating_table = (
        stats["rating_counts"]
        .rename("count")
        .rename_axis("rating")
        .to_frame()
    )

    rating_table["share"] = (
        rating_table["count"] / stats["n_ratings"]
    )

    rating_table.to_csv(out_dir / "rating_counts.csv")

    stats["user_counts"].rename(
        "rating_count"
    ).to_csv(out_dir / "ratings_per_user.csv")

    movie_table = movies.merge(
        stats["movie_counts"],
        on="movieId",
        how="left",
        validate="one_to_one",
    )

    movie_table["rating_count"] = (
        movie_table["rating_count"]
        .fillna(0)
        .astype("int64")
    )

    movie_table.to_csv(
        out_dir / "ratings_per_movie.csv",
        index=False,
    )

    stats["annual_counts"].rename_axis(
        "year_utc"
    ).rename("count").to_csv(out_dir / "annual_counts.csv")

    pd.Series(
        {
            "observed": stats["n_ratings"],
            "unobserved": (
                stats["possible_pairs"] - stats["n_ratings"]
            ),
        },
        name="count",
    ).rename_axis("pair_status").to_csv(
        out_dir / "matrix_counts.csv"
    )

    totals = [
        int(rating_table["count"].sum()),
        int(stats["user_counts"].sum()),
        int(movie_table["rating_count"].sum()),
        int(stats["annual_counts"].sum()),
    ]

    if any(total != stats["n_ratings"] for total in totals):
        raise RuntimeError(
            "Evidence table totals do not match the input rating count."
        )


def save_findings_and_metadata(
    stats,
    findings,
    input_metadata,
    out_dir,
):
    """Save English findings and the validation record."""

    lines = [
        "# MovieLens 25M — G04 Exploratory Data Analysis",
        "",
        f"Data source: [GroupLens MovieLens 25M]({SOURCE_URL})",
        "",
        "This analysis uses the G03 ratings.csv.gz and movies.csv.gz "
        "snapshot files validated against manifest.json.",
        "",
        "Each rating row represents one observed user–movie rating.",
        "The source dataset includes users with at least 20 ratings.",
        "The findings describe the recorded activity in this dataset.",
        "",
        "## Calculation conventions",
        "",
        "- The full snapshot is analysed without sampling.",
        "- Popularity is measured by rating count.",
        "- The top 10% uses movies with at least one rating.",
        "- The number of top-decile movies is rounded up.",
        "- Popularity ties are resolved by ascending movieId.",
        "- Sparsity uses all catalogue movies in movies.csv.gz.",
        "- User quantiles use linear interpolation.",
        "- Calendar years and dates use UTC.",
        "- The first and last years are treated as boundary years.",
        "",
    ]

    for index, finding in enumerate(findings, start=1):
        lines.extend(
            [
                f"## {index}. {finding['topic']}",
                "",
                f"**{finding['title']}**",
                "",
                finding["evidence"],
                "",
                finding["interpretation"],
                "",
                f"See Figure {index} in MovieLens_25M_EDA.pdf.",
                "",
            ]
        )

    lines.extend(
        [
            "## Subsequent model evaluation",
            "",
            "For G05 and recommender evaluation, define the core "
            "recommendation catalogue and popularity groups from "
            "training ratings.",
            "",
        ]
    )

    (out_dir / "findings.md").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    metadata = {
        "source": SOURCE_URL,
        "scope": "G04 descriptive EDA of the full G03 snapshot",
        "n_ratings": stats["n_ratings"],
        "n_users": stats["n_users"],
        "n_catalogue_movies": stats["n_catalogue_movies"],
        "n_rated_movies": stats["n_rated_movies"],
        "timezone": "UTC",
        "sampling": "None",
        "quantile_interpolation": "linear",
        "top_decile_rule": (
            "Ceiling of 10% of movies with at least one rating; "
            "descending count, ascending movieId"
        ),
        "sparsity_catalogue": "All movies in movies.csv.gz",
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "input_validation": input_metadata,
        "script_sha256": file_sha256(Path(__file__).resolve()),
    }

    (out_dir / "reproducibility.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )


def main():
    script_dir = Path(__file__).resolve().parent

    parser = argparse.ArgumentParser(
        description="Generate five EDA figures from the G03 snapshot."
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=script_dir / "data" / "processed" / "g03",
        help="Folder containing manifest.json and the gzip CSV files.",
    )

    parser.add_argument(
        "--out-dir",
        type=Path,
        default=script_dir / "eda_output",
        help="Folder for reports, figures and evidence tables.",
    )

    args = parser.parse_args()

    ratings, movies, input_metadata = read_data(args.data_dir)

    print("Calculating EDA statistics...", flush=True)
    stats = calculate_statistics(ratings, movies)
    findings = create_findings(stats)

    args.out_dir.mkdir(parents=True, exist_ok=True)

    print("Saving and checking evidence tables...", flush=True)
    save_evidence_tables(stats, movies, args.out_dir)

    print("Generating five figures and PDF...", flush=True)
    create_figures(stats, findings, args.out_dir)

    print("Saving findings and reproducibility record...", flush=True)
    save_findings_and_metadata(
        stats,
        findings,
        input_metadata,
        args.out_dir,
    )

    print("\nFive evidenced findings\n")

    for index, finding in enumerate(findings, start=1):
        print(f"{index}. {finding['topic']}")
        print(f"   {finding['evidence']}\n")

    print(f"Output folder: {args.out_dir.resolve()}")


if __name__ == "__main__":
    main()