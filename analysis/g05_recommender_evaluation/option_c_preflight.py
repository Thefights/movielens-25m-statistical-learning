"""Validate an explicit G05 Option C bundle and record a preflight audit."""
import argparse
from contextlib import contextmanager
from datetime import UTC, datetime
import hashlib
import io
from itertools import groupby
import json
from pathlib import Path
import platform
import re
import sys
import time

import numpy as np
import scipy
from scipy.sparse import csr_matrix

from .development_preflight import APPROVED_MANIFEST_SHA256


FILES = {"fit_manifest.json", "validation_fit_csr.npz", "validation_eligible_users.npy",
         "eligible_positives.npz"}
BOUNDARIES = ["2018-01-01T00:00:00Z", "2018-11-01T00:00:00Z"]
COUNTS = dict(ratings=22488700, movies=45074, eligible_users=5402, positive_users=5175,
              positive_pairs=105506, zero_positive_users=227, candidate_positions=240819837)
SEED = 20261122
PROVENANCE_HASHES = {"g03_ratings_sha256", "partition_manifest_sha256", "preparation_code_sha256",
                     "phase2_reference_sha256"}
CONFIG = dict(seed=SEED, bootstrap_seed=20261123, m1_neighbors=[20, 40, 80],
              m1_shrinkage=[0, 10], m1_min_overlap=2, m2_rank=[8, 16, 24],
              m2_penalty=[1, 10], m2_sweeps=10, selection="macro_recall_at_10",
              tie_tolerance=1e-12, tie_order="smaller size then stronger regularization")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    if path.is_symlink() or path.is_junction() or not path.is_file():
        raise ValueError(f"Expected a regular input file: {path.name}")
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return data


def load(bundle, manifest_sha256, config, config_sha256):
    """Parse only the verified byte snapshots. No other data source is consulted."""
    if bundle.is_symlink() or bundle.is_junction() or not bundle.is_dir():
        raise ValueError("Expected a regular bundle directory")
    if {p.name for p in bundle.iterdir()} != FILES | {"manifest.json"}:
        raise ValueError("Unexpected or missing bundle files")
    settings = json.loads(pinned(config, config_sha256))
    if settings != CONFIG:
        raise ValueError("Configuration differs from the frozen Stage 3 plan")
    manifest = json.loads(pinned(bundle / "manifest.json", manifest_sha256))
    source = manifest["provenance"]
    if (manifest["boundaries_utc"] != BOUNDARIES or manifest["counts"] != COUNTS
            or set(manifest["files"]) != FILES or not PROVENANCE_HASHES <= source.keys()
            or any(not re.fullmatch(r"[0-9a-f]{64}", source[key]) for key in PROVENANCE_HASHES)):
        raise ValueError("Unexpected bundle scope")
    if manifest["files"]["fit_manifest.json"] != APPROVED_MANIFEST_SHA256:
        raise ValueError("Fitting manifest differs from the approved Stage 1 manifest")
    fit_manifest = json.loads(pinned(bundle / "fit_manifest.json", APPROVED_MANIFEST_SHA256))
    for name, sha in fit_manifest["files"].items():
        if manifest["files"][name] != sha:
            raise ValueError(f"Unexpected fitting artifact digest: {name}")
    with np.load(io.BytesIO(pinned(bundle / "validation_fit_csr.npz",
                                    manifest["files"]["validation_fit_csr.npz"])), allow_pickle=False) as data:
        if sorted(data.files) != ["data", "indices", "indptr", "movie_ids"]:
            raise ValueError("Unexpected fitting archive members")
        items = data["movie_ids"]
        ratings = csr_matrix((data["data"], data["indices"], data["indptr"]),
                             shape=(len(data["indptr"]) - 1, len(items)))
    users = np.load(io.BytesIO(pinned(bundle / "validation_eligible_users.npy",
                                     manifest["files"]["validation_eligible_users.npy"])), allow_pickle=False)
    with np.load(io.BytesIO(pinned(bundle / "eligible_positives.npz",
                                    manifest["files"]["eligible_positives.npz"])), allow_pickle=False) as data:
        if sorted(data.files) != ["movie_id", "user_id"]:
            raise ValueError("Unexpected positive archive members")
        positive_users, positive_movies = data["user_id"], data["movie_id"]
    reconcile(ratings, items, users, positive_users, positive_movies)
    return ratings, items, users, positive_users, positive_movies, manifest


def reconcile(ratings, items, users, positive_users, positive_movies, expected=None):
    expected = COUNTS if expected is None else expected
    for ids in (items, users, positive_users, positive_movies):
        if ids.ndim != 1 or ids.dtype.kind not in "iu" or (ids <= 0).any():
            raise ValueError("Expected positive integer keys")
    if (np.any(items[1:] <= items[:-1]) or np.any(users[1:] <= users[:-1])
            or (users >= ratings.shape[0]).any() or not ratings.has_canonical_format
            or len(positive_users) != len(positive_movies)):
        raise ValueError("Invalid catalogue, cohort, or positive pairs")
    history = np.diff(ratings.indptr)[users]
    distinct = np.unique(positive_users)
    actual = dict(ratings=ratings.nnz, movies=len(items), eligible_users=len(users),
                  positive_users=len(distinct), positive_pairs=len(positive_users),
                  zero_positive_users=len(users) - len(distinct),
                  candidate_positions=int(np.sum(len(items) - history, dtype=np.int64)))
    if actual != expected or (history < 5).any() or (len(items) - history < 20).any():
        raise ValueError("Bundle counts or candidate support do not reconcile")
    pairs = list(zip(positive_users.tolist(), positive_movies.tolist(), strict=True))
    if pairs != sorted(set(pairs)) or not np.isin(distinct, users).all():
        raise ValueError("Unsorted, duplicate, or ineligible positive pairs")
    columns = {int(item): index for index, item in enumerate(items)}
    for user, positives in groupby(pairs, key=lambda pair: pair[0]):
        seen = set(ratings.indices[ratings.indptr[user]:ratings.indptr[user + 1]])
        if any(item not in columns or columns[item] in seen for _, item in positives):
            raise ValueError("Positive pair outside the common candidate universe")


@contextmanager
def open_audit(args):
    if args.audit.resolve().is_relative_to(args.bundle.resolve()):
        raise ValueError("Audit must be outside the input bundle")
    start = datetime.now(UTC)
    clock = time.perf_counter()
    audit = dict(started_utc=start.isoformat(), bundle=str(args.bundle.resolve()),
                 config=str(args.config.resolve()), output=str(args.audit.resolve()),
                 manifest_sha256=args.manifest_sha256, config_sha256=args.config_sha256,
                 python=platform.python_version(), executable=sys.executable,
                 numpy=np.__version__, scipy=scipy.__version__, seed=SEED,
                 bootstrap_seed=CONFIG["bootstrap_seed"],
                 code_sha256={p.name: digest(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("*.py"))})
    with args.audit.open("x", encoding="utf-8") as stream:
        try:
            yield audit
            audit.update(status="PASS")
        except Exception as error:
            audit.update(status="FAIL", error=str(error))
            raise
        finally:
            audit.update(ended_utc=datetime.now(UTC).isoformat(), seconds=time.perf_counter() - clock)
            json.dump(audit, stream, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "config", "audit"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    for name in ("manifest-sha256", "config-sha256"):
        parser.add_argument(f"--{name}", required=True)
    args = parser.parse_args()
    try:
        with open_audit(args) as audit:
            *_, manifest = load(args.bundle, args.manifest_sha256, args.config, args.config_sha256)
            audit.update(input_hashes=manifest["files"], provenance=manifest["provenance"],
                         counts=manifest["counts"])
    except (OSError, ValueError, KeyError, TypeError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
