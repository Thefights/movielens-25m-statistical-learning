"""Full-snapshot monthly rating activity for G04 E05."""
import gzip
import hashlib
import json
from calendar import monthrange
from collections import Counter
from datetime import UTC, datetime

import numpy as np
import pandas as pd


def file_hash(path, opener=open):
    with opener(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def g03_timestamp_source(ratings_path, config_path):
    config = json.loads(config_path.read_text(encoding="utf-8"))
    spec = config["tables"]["ratings.csv"]
    manifest = json.loads((ratings_path.parent / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["tables"]["ratings.csv"]
    compressed = file_hash(ratings_path)
    canonical = file_hash(ratings_path, gzip.open)
    if (entry["file"] != ratings_path.name or spec["schema"]["timestamp"] != "int64"
            or entry["output_rows"] != spec["rows"] or entry["input_rows"] != spec["rows"]
            or compressed != entry["output_sha256"]
            or canonical != entry["canonical_sha256"] or canonical != spec["sha256"]):
        raise ValueError("G03 ratings manifest, timestamp schema, or SHA-256 mismatch")
    return config, dict(path=str(ratings_path), compressed_sha256=compressed, canonical_sha256=canonical)


def anniversary_utc(latest, years):
    """Subtract calendar years at the same UTC time, clamping Feb 29 when needed."""
    year = latest.year - years
    return latest.replace(year=year, day=min(latest.day, monthrange(year, latest.month)[1]))


def timestamp_chunks(path, lower, upper, chunk_rows):
    for chunk in pd.read_csv(
        path, usecols=["timestamp"], dtype="string", keep_default_na=False,
        skip_blank_lines=False, encoding="utf-8", chunksize=chunk_rows,
    ):
        raw = chunk["timestamp"]
        if not raw.str.fullmatch(r"[0-9]+", na=False).all():
            raise ValueError("Null, non-integer or invalid timestamp; expected Unix seconds")
        try:
            values = raw.astype("int64").to_numpy()
        except (ValueError, OverflowError) as error:
            raise ValueError("Timestamp is outside the int64 domain") from error
        if ((values < lower) | (values >= upper)).any():
            raise ValueError("Timestamp is outside the published UTC snapshot window")
        if len(values):
            yield values


def summarize_timestamps(path, *, expected, lower, upper, chunk_rows=500_000):
    """Count UTC months and exact trailing windows in two bounded-memory passes."""
    months = Counter()
    first, last, total = upper, lower, 0
    for values in timestamp_chunks(path, lower, upper, chunk_rows):
        first, last = min(first, int(values.min())), max(last, int(values.max()))
        total += len(values)
        utc_months = values.astype("datetime64[s]").astype("datetime64[M]").astype("int64")
        keys, counts = np.unique(utc_months, return_counts=True)
        months.update(dict(zip(keys.tolist(), counts.tolist())))
    if not total or total != expected or sum(months.values()) != total:
        raise ValueError(f"Monthly counts do not reconcile: {total:,} records; expected {expected:,}")

    earliest, latest = (datetime.fromtimestamp(stamp, UTC) for stamp in (first, last))
    years = (1, 3, 5)
    cutoffs = [anniversary_utc(latest, year) for year in years]
    cutoff_seconds = [int(cutoff.timestamp()) for cutoff in cutoffs]
    trailing = [0] * len(years)
    rescanned = 0
    for values in timestamp_chunks(path, lower, upper, chunk_rows):
        rescanned += len(values)
        for index, cutoff in enumerate(cutoff_seconds):
            trailing[index] += int(((values >= cutoff) & (values <= last)).sum())
    if rescanned != total or not 0 <= trailing[0] <= trailing[1] <= trailing[2] <= total:
        raise ValueError("Trailing year windows do not reconcile")

    periods = pd.period_range(earliest.date(), latest.date(), freq="M")
    monthly = pd.Series([months[period.ordinal] for period in periods], index=periods, name="ratings")
    if int(monthly.sum()) != total:
        raise ValueError("The complete UTC month range does not reconcile")
    windows = pd.DataFrame({
        "years": years, "start_utc_inclusive": [cutoff.isoformat() for cutoff in cutoffs],
        "end_utc_inclusive": latest.isoformat(), "ratings": trailing,
        "before_window": [total - count for count in trailing],
        "share_pct": [100 * count / total for count in trailing],
    })
    peak = int(monthly.max())
    summary = dict(
        ratings=total, earliest_utc=earliest.isoformat(), latest_utc=latest.isoformat(),
        calendar_months=len(monthly), active_months=int(monthly.gt(0).sum()),
        peak_months=[str(period) for period in monthly[monthly.eq(peak)].index],
        peak_ratings=peak, zero_months=[str(period) for period in monthly[monthly.eq(0)].index],
    )
    return summary, monthly, windows


def analyze_temporal_activity(ratings_path, config_path):
    config, provenance = g03_timestamp_source(ratings_path, config_path)
    result = summarize_timestamps(
        ratings_path, expected=config["tables"]["ratings.csv"]["rows"],
        lower=config["rating_timestamp_min_inclusive"], upper=config["rating_timestamp_max_exclusive"],
        chunk_rows=config["chunk_rows"],
    )
    return *result, provenance


def monthly_activity_figure(monthly):
    from matplotlib import pyplot as plt

    figure, ax = plt.subplots(figsize=(9, 4), layout="constrained")
    ax.plot(monthly.index.to_timestamp(), monthly.values, color="#28698a", lw=1.3)
    ax.set(title=f"Observed MovieLens 25M ratings by UTC month · {monthly.sum():,} records",
           xlabel="Calendar month (UTC)", ylabel="Rating records", ylim=(0, None))
    ax.ticklabel_format(axis="y", style="plain")
    ax.grid(axis="y", alpha=.2)
    return figure
