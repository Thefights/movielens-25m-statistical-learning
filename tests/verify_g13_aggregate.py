"""Recheck G13 using named aggregate reports, source files and journals only."""

import argparse
from collections import Counter
from datetime import datetime
import hashlib
from itertools import product
import json
from math import isfinite
from pathlib import Path
import re
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(root, path, pin=None):
    data = (root / path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if pin is not None:
        require(digest == pin, f"SHA-256 mismatch for {path}")
    print(f"SHA256 {digest}  {path}")
    return data.decode("utf-8-sig")


def load(root, path, pin=None):
    return json.loads(read(root, path, pin))


def setting(settings):
    return settings["rank"], settings["penalty"]


def verify(root):
    repo = "movielens-25m-statistical-learning"
    docs = f"{repo}/docs"
    modules = f"{repo}/analysis/g05_recommender_evaluation"
    stage = "reports/g05_independent"
    stage3 = f"{stage}/stage3_option_c"
    stage4 = f"{stage}/stage4"
    freeze_pin = "c946b0fa10023ffd512589f521193a0b703dcbb609790a4ee265ca3af6027f35"
    aggregate = load(root, f"{docs}/G05_Aggregate_Evaluation_Results.json",
                     "214685240055a9577c5dff91775d241cf4f87f371898dec71eb9c568de7a5938")
    freeze = load(root, f"{docs}/G05_Frozen_Model_Configuration.json", freeze_pin)
    load(root, f"{stage4}/frozen_models.json", freeze_pin)
    require(len(freeze["approved_model_code"]) == 7, "Wrong frozen module count")
    for name, pin in freeze["approved_model_code"].items():
        require(Path(name).name == name and Path(name).suffix == ".py", "Unexpected source name")
        read(root, f"{modules}/{name}", pin)

    journal = [json.loads(line) for line in read(root, f"{stage3}/recovery_run/progress.jsonl",
               "4702745ee902c6d13b2a2bdaa9f8605fe5aed24fe4062c5585e03d5b638c58d0").splitlines()]
    provenance = journal[0]["provenance"]
    require(journal[0]["event"] == "preflight_pass" and provenance["code"] == freeze["approved_model_code"],
            "Recovery preflight provenance differs from freeze")
    config = load(root, f"{stage3}/config.json", provenance["config"])
    read(root, f"{stage3}/authorized_validation_progress.jsonl", provenance["original_progress_sha256"])
    read(root, f"{stage3}/recover_validation.py", provenance["recovery_wrapper_sha256"])
    require(config["m2_sweeps"] == freeze["m2_sweeps"] == 10
            and config["seed"] == freeze["fit_seed"] == 20261122
            and config["bootstrap_seed"] == freeze["bootstrap_seed"] == 20261123
            and config["selection"] == "macro_recall_at_10"
            and config["tie_order"] == "smaller size then stronger regularization"
            and config["tie_tolerance"] == 1e-12, "Frozen selection or fitting policy differs")

    grid = set(product(config["m2_rank"], config["m2_penalty"]))
    results = aggregate["models"]["M2"]
    rows = results["validation_grid"]
    require(len(rows) == 6 and {setting(row["settings"]) for row in rows} == grid, "Grid differs")
    rows = sorted(rows, key=lambda row: -row["metrics"]["recall_at_10"])
    best = rows[0]["metrics"]["recall_at_10"]
    tied = [row for row in rows if best - row["metrics"]["recall_at_10"] <= config["tie_tolerance"]]
    selected = min(tied, key=lambda row: (row["settings"]["rank"], -row["settings"]["penalty"]))
    require(selected["settings"] == freeze["models"]["M2"] == results["settings"]
            and selected["metrics"] == freeze["validation"]["M2"], "Selected row differs from freeze")
    print(f"PASS selection: {setting(selected['settings'])}, Recall@10={100 * best:.10f}%, "
          f"gap={100 * (best - rows[1]['metrics']['recall_at_10']):.10f} pp, tie-set size={len(tied)}")

    report = read(root, f"{stage3}/recovery_run/STAGE3_REPORT.md",
                  "4c97a3700d42aed7fcd4d060dbac68bc4bb796e02d7c824c7817f6a5fe56b60f")
    reported = {}
    for line in report.splitlines():
        if line.startswith("| M2 |"):
            _, settings, *cells = (cell.strip() for cell in line.split("|")[1:-1])
            penalty = int(re.search(r"'penalty': (\d+)", settings)[1])
            rank = int(re.search(r"'rank': (\d+)", settings)[1])
            reported[rank, penalty] = cells
    require(set(reported) == grid, "Stage 3 presentation grid differs")
    metrics = ("recall_at_10", "precision_at_10", "recall_at_20", "coverage", "tail_slot_share")
    starts = {setting(event["settings"]): datetime.fromisoformat(event["utc"])
              for event in journal if event.get("family") == "M2" and event["event"] == "started"}
    finishes = {setting(event["settings"]): datetime.fromisoformat(event["utc"])
                for event in journal if event.get("family") == "M2" and event["event"] == "completed"}
    counts = Counter(event["event"] for event in journal)
    require(set(starts) == set(finishes) == grid and counts["started"] == counts["completed"] == 13
            and counts["skipped"] == 0, "Unexpected recovery event set")
    for row in rows:
        key = setting(row["settings"])
        actual = reported[key]
        expected = [f"{100 * row['metrics'][metric]:.4f}%" for metric in metrics]
        require(actual[:5] == expected and actual[5:8] == ["100.0000%", "0 / 0", "0 / 0"],
                f"Stage 3 published row differs for {key}")
        elapsed = (finishes[key] - starts[key]).total_seconds()
        require(isfinite(elapsed) and elapsed > 0, f"Invalid recorded elapsed time for {key}")
        print(f"Stage 3 rank={key[0]} penalty={key[1]} metrics={','.join(expected)} "
              f"journal_s={elapsed:.6f} measured_s={actual[8]} sampled_MiB={actual[9]} "
              f"objective_endpoints={actual[10]}")
    print("PASS: 30 displayed metric cells, six published coverage/fallback rows and 13 completions")

    end = journal[-1]
    require(end["event"] == "ended" and end["sha256"] == freeze["stage3_validation_sha256"]
            == aggregate["sources_sha256"]["stage3"]
            and datetime.fromisoformat(end["utc"]) < datetime.fromisoformat(freeze["frozen_utc"]),
            "Recorded validation/freeze chronology differs")
    print(f"PASS recorded chronology: validation {end['utc']} then freeze {freeze['frozen_utc']}")
    print(f"HISTORICAL validation result digest reference: {end['sha256']}")

    meta = load(root, f"{stage4}/recommendations/recommendations_manifest.json",
                "6f469ef272f83bf0f47101578736a3bf1d64ce846ddb39a811d023e669167f24")
    pins = load(root, f"{stage4}/bundle_pins.json")
    commands = load(root, f"{stage4}/commands_and_code_hashes.json")
    require(len(commands["code"]) == 4, "Unexpected Stage 4 script count")
    for name, pin in commands["code"].items():
        require(Path(name).name == name and Path(name).suffix == ".py", "Unexpected script name")
        read(root, f"{stage4}/{name}", pin)
    p = meta["provenance"]
    require(p["freeze"] == freeze_pin and p["model_code"] == freeze["approved_model_code"]
            and p["fit_manifest"] == pins["fit"] and p["runner_sha256"] == commands["code"]["score_final.py"]
            and meta["catalogue"] == pins["counts"]["catalogue"] == aggregate["counts"]["catalogue"],
            "Stage 4 manifest references differ")
    require(results["finite_positions"] == aggregate["counts"]["candidate_positions"]
            == pins["counts"]["candidate_positions"]
            and set(results["fallback"]) == {"fallback_users_10", "fallback_users_20",
                                             "fallback_slots_10", "fallback_slots_20"}
            and not any(results["fallback"].values()), "Stage 4 aggregate score diagnostics differ")
    print("PASS Stage 4 published evidence: manifest pins, 100% finite positions and zero fallback")
    print("BOUNDARY: private traces, historical payload hashes and first label access were not replayed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", nargs="?", type=Path, default=Path.cwd())
    print(f"Python {sys.version.split()[0]}")
    verify(parser.parse_args().workspace)
