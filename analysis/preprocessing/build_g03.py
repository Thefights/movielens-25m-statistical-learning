"""Publish the reviewed G03 snapshot as lossless, typed-on-read CSV files."""

import argparse
import csv
import gzip
import hashlib
import json
import platform
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
import pandas as pd


CONFIG = Path(__file__).with_name("g03_config.json")
BLOCK = 8 * 1024 * 1024


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compress_input(source, target, config, spec):
    sha = hashlib.sha256()
    with source.open("rb") as raw, target.open("xb") as output:
        with gzip.GzipFile(
            filename="", mode="wb", fileobj=output, mtime=0,
            compresslevel=config["gzip_level"],
        ) as compressed:
            while block := raw.read(BLOCK):
                sha.update(block)
                compressed.write(block)
    require(sha.hexdigest() == spec["sha256"], f"{source}: unexpected snapshot hash")


def checked_keys(frame, columns, previous, unique):
    keys = frame[columns[0]].to_numpy(dtype=np.int64)
    if len(columns) == 2:
        keys = (keys << 32) + frame[columns[1]].to_numpy(dtype=np.int64)
    if previous is not None:
        keys = np.concatenate(([previous], keys))
    differences = np.diff(keys)
    return keys[-1], not (
        np.any(differences < 0) or (unique and np.any(differences == 0))
    )


def validate_table(name, path, config, spec, domains):
    schema = spec["schema"]
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        header = next(csv.reader(stream, strict=True))
    require(header == list(schema), f"{name}: unexpected header {header}")
    distinct = {col: set() for col in spec["order"]}
    previous = None
    rows = 0
    for frame in pd.read_csv(
        path, dtype="string", encoding="utf-8", keep_default_na=False,
        on_bad_lines="error", chunksize=config["chunk_rows"],
    ):
        location = f"{name}, data rows {rows + 1}–{rows + len(frame)}"
        require(not frame.empty, f"{name}: empty chunk")
        for col, kind in schema.items():
            values = frame[col]
            if kind.startswith("int"):
                require(values.str.fullmatch(r"[0-9]+").all(), f"{location}: invalid {col}")
                integers = values.astype("int64")
                require(
                    integers.gt(0).all() and integers.le(np.iinfo(kind).max).all(),
                    f"{location}: {col} outside {kind} domain",
                )
                frame[col] = integers.astype(kind)
            elif kind == "float64":
                require(
                    values.str.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?").all(),
                    f"{location}: invalid {col}",
                )
                numbers = values.astype(kind)
                if col == "rating":
                    valid = numbers.between(.5, 5) & (numbers * 2 == np.rint(numbers * 2))
                else:
                    valid = numbers.between(0, 1)
                require(valid.all(), f"{location}: {col} outside domain")
            elif col in {"imdbId", "tmdbId"}:
                pattern = r"[0-9]+" if col == "imdbId" else r"[0-9]*"
                require(values.str.fullmatch(pattern).all(), f"{location}: invalid {col}")
            elif name != "tags.csv":
                require(values.str.strip().ne("").all(), f"{location}: blank {col}")
        if name == "ratings.csv":
            require(
                frame.timestamp.between(
                    config["rating_timestamp_min_inclusive"],
                    config["rating_timestamp_max_exclusive"],
                    inclusive="left",
                ).all(),
                f"{location}: timestamp outside the published calendar window",
            )
        for col in distinct:
            ids = set(frame[col].unique())
            if col in domains:
                require(ids <= domains[col], f"{location}: unknown {col}")
            distinct[col].update(ids)
        previous, ordered = checked_keys(frame, spec["order"], previous, spec["unique_order_key"])
        require(ordered, f"{location}: order or key uniqueness violation")
        rows += len(frame)
    require(rows == spec["rows"], f"{name}: {rows} rows, expected {spec['rows']}")
    return rows, distinct


def build(raw, destination):
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    raw, destination = raw.resolve(), destination.resolve()
    if destination.is_relative_to(raw) or raw.is_relative_to(destination):
        raise ValueError("Raw and output paths must be separate")
    if destination.exists():
        raise FileExistsError(f"Refusing to replace {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    domains, tables = {}, {}
    with tempfile.TemporaryDirectory(prefix=".g03-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "build"
        stage.mkdir()
        for name, spec in config["tables"].items():
            print(f"Building and validating {name}", flush=True)
            target = stage / f"{name}.gz"
            compress_input(raw / name, target, config, spec)
            rows, ids = validate_table(name, target, config, spec, domains)
            if name == "movies.csv":
                domains["movieId"] = ids["movieId"]
            elif name == "ratings.csv":
                require(len(ids["userId"]) == config["distinct_rating_users"], "Rating user count changed")
                require(len(ids["movieId"]) == config["distinct_rated_movies"], "Rated movie count changed")
                domains["userId"] = ids["userId"]
            elif name == "links.csv":
                require(ids["movieId"] == domains["movieId"], "Link catalogue mismatch")
            elif name == "genome-tags.csv":
                domains["tagId"] = ids["tagId"]
            elif name == "genome-scores.csv":
                require(
                    ids["tagId"] == domains["tagId"] and rows == len(ids["movieId"]) * len(ids["tagId"]),
                    "Incomplete Genome grid",
                )
            tables[name] = {
                "file": target.name,
                "input_sha256": spec["sha256"],
                "canonical_sha256": spec["sha256"],
                "output_sha256": digest(target),
                "input_rows": spec["rows"],
                "output_rows": rows,
                "distinct_order_columns": {col: len(keys) for col, keys in ids.items()},
                "schema": spec["schema"],
                "order": spec["order"],
            }
        manifest = {
            "transformation": "Lossless gzip; preserve exact UTF-8 CSV bytes and verified source order",
            "configuration_sha256": digest(CONFIG),
            "configuration": config,
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "zlib": zlib.ZLIB_RUNTIME_VERSION,
            },
            "tables": tables,
        }
        with (stage / "manifest.json").open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        stage.rename(destination)
    print(f"Published {destination}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/processed/g03"))
    args = parser.parse_args()
    try:
        build(args.raw, args.out)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
