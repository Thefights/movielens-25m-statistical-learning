"""Verify the approved Stage 1 fitting and validation-cohort inputs."""
import argparse
import hashlib
import json
from pathlib import Path


APPROVED_MANIFEST_SHA256 = "b0db33c5198dd92ee70250d8563a2c0636b31032a01319efbacc8a3b0db3b93e"
ARTIFACTS = {"validation_fit_csr.npz", "validation_eligible_users.npy"}


def verify_bundle(folder, *, expected_manifest=APPROVED_MANIFEST_SHA256):
    """Verify names and bytes before any numeric loader receives the files."""
    if folder.name != "development" or folder.is_symlink() or folder.is_junction():
        raise ValueError("Expected a regular development directory")
    folder = folder.resolve(strict=True)
    files = {path.name: path for path in folder.iterdir()}
    if files.keys() != ARTIFACTS | {"manifest.json"}:
        raise ValueError("Unexpected development bundle contents")
    for path in files.values():
        if not path.is_file() or path.is_symlink() or path.resolve().parent != folder:
            raise ValueError("Expected regular files inside the development directory")
    raw = files["manifest.json"].read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_manifest:
        raise ValueError("Development manifest does not match its approved digest")
    manifest = json.loads(raw)
    if (manifest.get("only_pre_cutoff_rating_values") is not True
            or manifest.get("cutoff_utc") != "2018-01-01"
            or manifest.get("training_rows") != 22_488_700
            or manifest.get("eligible_validation_users") != 5_402
            or manifest["files"].keys() != ARTIFACTS):
        raise ValueError("Unexpected development scope")
    for name, approved_sha256 in manifest["files"].items():
        with files[name].open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != approved_sha256:
                raise ValueError(f"Development artifact hash mismatch: {name}")
    return {"status": "PASS", "manifest_sha256": expected_manifest,
            "files": manifest["files"], "fit_rows": manifest["training_rows"],
            "validation_user_ids": manifest["eligible_validation_users"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify_bundle(args.development), indent=2))
