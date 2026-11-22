"""Verify two G03 builds against the raw snapshot without importing the builder."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path


ROWS = {
    "movies.csv": 62_423,
    "ratings.csv": 25_000_095,
    "links.csv": 62_423,
    "tags.csv": 1_093_360,
    "genome-tags.csv": 1_128,
    "genome-scores.csv": 15_584_448,
}
BLOCK = 8 * 1024 * 1024


def check(condition, message):
    if not condition:
        raise ValueError(message)


def compare_bytes(raw, primary, repeat):
    digest = hashlib.sha256()
    with raw.open("rb") as original, gzip.open(primary, "rb") as first, gzip.open(repeat, "rb") as second:
        while True:
            block = original.read(BLOCK)
            check(block == first.read(BLOCK) == second.read(BLOCK), f"Content mismatch for {raw.name}")
            if not block:
                return digest.hexdigest()
            digest.update(block)


def rows(path, header, stats):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as source:
        reader = csv.reader(source, strict=True)
        check(next(reader) == header, f"Unexpected {path.name} header")
        count = 0
        for count, row in enumerate(reader, 1):
            if len(row) != len(header):
                raise ValueError(f"{path.name}: wrong width at record {count}")
            yield row
    stats[path.name] = count
    check(count == ROWS[path.name.removesuffix(".gz")], f"{path.name}: incorrect row count {count}")


def inspect(primary):
    counts = {}
    catalog = set()
    no_genres = 0
    for movie, title, genres in rows(primary / "movies.csv.gz", ["movieId", "title", "genres"], counts):
        value = int(movie)
        check(value > 0 and value not in catalog and title.strip() and genres.strip(), "Invalid movie row")
        catalog.add(value)
        no_genres += genres == "(no genres listed)"

    users, rated = set(), set()
    levels = {f"{half / 2:.1f}" for half in range(1, 11)}
    previous_user = previous_movie = 0
    for user, movie, rating, stamp in rows(
        primary / "ratings.csv.gz", ["userId", "movieId", "rating", "timestamp"], counts
    ):
        u, m, t = int(user), int(movie), int(stamp)
        if (
            not (user.isascii() and user.isdecimal() and movie.isascii() and movie.isdecimal()
                 and stamp.isascii() and stamp.isdecimal())
            or u <= 0 or m not in catalog or rating not in levels
            or not 789609600 <= t < 1574380800
        ):
            raise ValueError(f"Invalid required rating field for pair {(u, m)}")
        if u < previous_user or (u == previous_user and m <= previous_movie):
            raise ValueError(f"Unsorted or duplicate rating pair {(u, m)}")
        previous_user, previous_movie = u, m
        users.add(u)
        rated.add(m)

    link_ids, tagged, tag_users, genome, genome_tags = set(), set(), set(), set(), set()
    missing_tmdb = blank_tags = 0
    for movie, imdb, tmdb in rows(primary / "links.csv.gz", ["movieId", "imdbId", "tmdbId"], counts):
        m = int(movie)
        check(m not in link_ids and imdb.isascii() and imdb.isdecimal(), "Invalid link row")
        check(not tmdb or (tmdb.isascii() and tmdb.isdecimal()), "Invalid TMDB identifier")
        link_ids.add(m)
        missing_tmdb += not tmdb
    check(link_ids == catalog, "Link catalogue mismatch")
    for user, movie, tag, stamp in rows(
        primary / "tags.csv.gz", ["userId", "movieId", "tag", "timestamp"], counts
    ):
        u, m = int(user), int(movie)
        check(u in users and m in catalog and int(stamp) > 0, "Invalid tag reference or timestamp")
        tagged.add(m)
        tag_users.add(u)
        blank_tags += not tag.strip()
    for tag_id, tag in rows(primary / "genome-tags.csv.gz", ["tagId", "tag"], counts):
        key = int(tag_id)
        check(key > 0 and key not in genome_tags and tag.strip(), "Invalid Genome tag")
        genome_tags.add(key)
    previous = (0, 0)
    seen_tags = set()
    for movie, tag_id, relevance in rows(
        primary / "genome-scores.csv.gz", ["movieId", "tagId", "relevance"], counts
    ):
        m, t = key = (int(movie), int(tag_id))
        if key <= previous or m not in catalog or t not in genome_tags or not 0 <= float(relevance) <= 1:
            raise ValueError(f"Invalid, unsorted, or duplicate Genome key {key}")
        previous = key
        genome.add(m)
        seen_tags.add(t)
    check(
        seen_tags == genome_tags and counts["genome-scores.csv.gz"] == len(genome) * len(genome_tags),
        "Incomplete Genome grid",
    )
    check((len(users), len(rated), len(catalog)) == (162_541, 59_047, 62_423), "Entity counts changed")
    return {
        "rows": counts,
        "distinct_rating_users": len(users),
        "distinct_rated_movies": len(rated),
        "catalogue_movies": len(catalog),
        "duplicate_rating_pairs": 0,
        "invalid_or_missing_required_rating_fields": 0,
        "orphan_rating_movie_ids": 0,
        "unrated_catalogue_movies": len(catalog - rated),
        "catalogue_movies_without_genres": no_genres,
        "empty_tmdb_ids": missing_tmdb,
        "whitespace_only_or_empty_tags": blank_tags,
        "catalogue_movies_without_tags": len(catalog - tagged),
        "rating_users_without_tags": len(users - tag_users),
        "catalogue_movies_without_genome": len(catalog - genome),
        "rated_movies_without_genome": len(rated - genome),
    }


def file_hash(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def verify(raw, primary, repeat):
    check(len({p.resolve() for p in (raw, primary, repeat)}) == 3, "Separate raw and build directories required")
    manifests = [json.loads((folder / "manifest.json").read_text(encoding="utf-8")) for folder in (primary, repeat)]
    config_digest = file_hash(Path(__file__).with_name("g03_config.json"))
    check(all(m["configuration_sha256"] == config_digest for m in manifests), "Build configuration mismatch")
    files = {}
    for name in ROWS:
        print(f"Comparing both builds with raw {name}", flush=True)
        a, b = (folder / f"{name}.gz" for folder in (primary, repeat))
        canonical = compare_bytes(raw / name, a, b)
        first, second = file_hash(a), file_hash(b)
        for manifest, compressed in zip(manifests, (first, second)):
            entry = manifest["tables"][name]
            check(
                entry["input_sha256"] == entry["canonical_sha256"] == canonical
                and entry["output_sha256"] == compressed
                and entry["input_rows"] == entry["output_rows"] == ROWS[name],
                f"Manifest mismatch for {name}",
            )
        check(first == second, f"Compressed SHA-256 mismatch for {name}")
        files[name] = {
            "canonical_sha256": canonical,
            "primary_output_sha256": first,
            "repeat_output_sha256": second,
            "identical_compressed_bytes": first == second,
            "both_decompress_byte_for_byte_to_raw": True,
        }
    print("Independently parsing and checking all primary output records", flush=True)
    counts = inspect(primary)
    return {"status": "PASS", "configuration_sha256": config_digest, "tables": files, "independent_counts": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--primary", type=Path, default=Path("data/processed/g03"))
    parser.add_argument("--repeat", type=Path, default=Path("data/processed/g03-repeat"))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(args.raw, args.primary, args.repeat), indent=2)
    if args.report:
        protected = (args.raw, args.primary, args.repeat)
        check(not any(args.report.resolve().is_relative_to(p.resolve()) for p in protected), "Report path is protected")
        with args.report.open("x", encoding="utf-8", newline="\n") as report:
            report.write(result + "\n")
    print(result)
