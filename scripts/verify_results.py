#!/usr/bin/env python3
"""Check the README's results tables against the receipts under ``results/``.

Every number in the two results tables of ``README.md`` is read back from the
receipt files it claims to come from, and those files are checked against one
another and against their own receipt:

* the SHA-256 of every file under ``results/`` equals the hash its
  ``receipt.json`` records for that path, and every receipt names the pinned
  revision and a passing gate;
* the figures the ``checks.json`` detail strings report agree with the JSON
  fields of ``truth-comparison.json``, ``disagreement.json``,
  ``gps-aiding.json``, ``end-state.json`` and the declared bounds in
  ``manifest.json``;
* the E1 percentiles and maxima are recomputed from the per-sample arrays in
  ``truth-comparison.json`` (the 95th percentile by linear interpolation, the
  convention the recorded values follow);
* each README row equals the values read from that run's receipts.

Standard library only. Run from anywhere: ``python scripts/verify_results.py``.
Exit status 0 when every check holds, 1 otherwise.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
README = ROOT / "README.md"
PIN = "3698fd3243333c1c3350f7f181f63d2920730a03"

RUNS = {
    "C1": "p01l-e1ab-C1-20260930T173942Z",
    "C2": "p01l-e1ab-C2-20260930T174328Z",
    "C3": "p01l-e1ab-C3-20260930T175425Z",
    "C4b": "p01l-e1ab-C4b-20260930T180303Z",
}

TABLE1_KEY = "p95 horizontal"
TABLE2_KEY = "Valid fraction"


class Mismatch(Exception):
    pass


def need(pattern: str, text: str, source: str):
    match = re.search(pattern, text)
    if match is None:
        raise Mismatch(f"{source}: no match for {pattern!r} in {text!r}")
    return match.groups()


def percentile(values: list[float], q: float) -> float:
    """The q-th percentile by linear interpolation of the sorted samples."""
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q / 100.0
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (position - low) * (ordered[high] - ordered[low])


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_integrity(label: str, run_dir: Path) -> dict:
    receipt = load_json(run_dir / "receipt.json")
    if not receipt["code_revision"].startswith(PIN):
        raise Mismatch(f"{label}: code_revision {receipt['code_revision']} is not at {PIN}")
    if receipt["gate_status"] != "pass" or receipt["status"] != "complete":
        raise Mismatch(f"{label}: gate_status {receipt['gate_status']}, status {receipt['status']}")
    recorded = {item["path"]: item["sha256"] for item in receipt["artifacts"]}
    for path in sorted(p for p in run_dir.rglob("*") if p.is_file() and p.name != "receipt.json"):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        relative = str(path.relative_to(run_dir))
        if recorded.get(relative) != digest:
            raise Mismatch(f"{label}: {relative} does not match the hash in receipt.json")
    return receipt


def read_run(label: str) -> dict:
    run_dir = RESULTS / RUNS[label]
    receipt = verify_integrity(label, run_dir)
    run_a = run_dir / "run-a"
    checks = {item["name"]: item for item in load_json(run_a / "checks.json")}
    if any(item["status"] != "pass" for item in checks.values()):
        raise Mismatch(f"{label}: a check in checks.json is not a pass")
    manifest = load_json(run_dir / "manifest.json")
    truth = load_json(run_a / "truth-comparison.json")
    disagreement = load_json(run_a / "disagreement.json")
    gps = load_json(run_a / "gps-aiding.json")
    end_state = load_json(run_a / "end-state.json")
    bounds = manifest["bounds"]

    detail = {name: item["detail"] for name, item in checks.items()}
    e1 = need(
        r"over (\d+) joined samples \((\d+) unjoined\): p95 horizontal ([\d.]+) m, "
        r"p95 vertical ([\d.]+) m, max horizontal ([\d.]+) m, max vertical ([\d.]+) m "
        r"against \(([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)\) m",
        detail["E1"], f"{label} E1",
    )
    f13 = need(r"(\d+) publishes; max gap ([\d.]+) s against the ([\d.]+) s bound",
               detail["F1/F3"], f"{label} F1/F3")
    f2 = need(r"published-state age max ([\d.]+) s against the ([\d.]+) s bound",
              detail["F2"], f"{label} F2")
    h1 = need(r"valid fraction ([\d.]+) against ([\d.]+)", detail["H1"], f"{label} H1")
    h3 = need(r"p95 ([\d.]+) m, max ([\d.]+) m against \(([\d.]+), ([\d.]+)\) m",
              detail["H3"], f"{label} H3")
    g4 = need(r"(\d+) SYS_STATUS samples without the GPS-present bit, (\d+) GPS_RAW_INT",
              detail["G4"], f"{label} G4")
    end = need(r"roll (-?[\d.]+) deg, pitch (-?[\d.]+) deg against the ([\d.]+) deg tolerance",
               detail["end_state"], f"{label} end_state")
    if checks["bridge_truth_republish"]["status"] != "pass":
        raise Mismatch(f"{label}: bridge_truth_republish is not a pass")

    def same(what: str, from_detail: str, value: float, digits: int) -> str:
        rendered = f"{value:.{digits}f}"
        if from_detail != rendered:
            raise Mismatch(f"{label}: {what} is {from_detail} in checks.json and {rendered} in its JSON file")
        return from_detail

    # checks.json against the JSON evidence files.
    same("joined samples", e1[0], truth["joined_samples"], 0)
    same("unjoined samples", e1[1], truth["unjoined"], 0)
    same("p95 horizontal", e1[2], truth["p95_horizontal_error_m"], 3)
    same("p95 vertical", e1[3], truth["p95_vertical_error_m"], 3)
    same("max horizontal", e1[4], truth["max_horizontal_error_m"], 3)
    same("max vertical", e1[5], truth["max_vertical_error_m"], 3)
    for name, value, bound, digits in (
        ("p95 horizontal bound", e1[6], bounds["error_p95_horizontal_m"], 2),
        ("p95 vertical bound", e1[7], bounds["error_p95_vertical_m"], 2),
        ("max horizontal bound", e1[8], bounds["error_max_horizontal_m"], 2),
        ("max vertical bound", e1[9], bounds["error_max_vertical_m"], 2),
        ("max publish gap bound", f13[2], bounds["max_publish_gap_ms"] / 1000.0, 3),
        ("published-state age bound", f2[1], bounds["published_state_age_max_ms"] / 1000.0, 3),
        ("valid fraction minimum", h1[1], bounds["valid_fraction_min"], 2),
        ("disagreement p95 bound", h3[2], bounds["disagreement_p95_m"], 2),
        ("disagreement max bound", h3[3], bounds["disagreement_max_m"], 2),
    ):
        same(name, value, bound, digits)
    same("disagreement p95", h3[0], disagreement["p95_m"], 3)
    same("disagreement max", h3[1], disagreement["max_m"], 3)
    if g4[0] != str(gps["sys_status_samples"]) or g4[1] != str(gps["gps_raw_int_samples"]):
        raise Mismatch(f"{label}: G4 counts differ from gps-aiding.json")
    if gps["sys_status_gps_present"] != 0:
        raise Mismatch(f"{label}: a SYS_STATUS sample carries the GPS-present bit")
    same("roll after landing", end[0], end_state["roll_deg"], 2)
    same("pitch after landing", end[1], end_state["pitch_deg"], 2)
    same("end-state tolerance", end[2], end_state["tolerance_deg"], 1)
    same("valid fraction", h1[0], manifest["valid_fraction"], 4)
    if manifest["bridge_truth_published"] != 0 or manifest["truth_republish"] is not False:
        raise Mismatch(f"{label}: the manifest does not record the truth feed as off")

    # The E1 figures, recomputed from the per-sample arrays.
    samples = truth["samples"]
    horizontal = [item["error_horizontal_m"] for item in samples]
    vertical = [item["error_vertical_m"] for item in samples]
    for item in samples:
        estimate, truth_pose = item["estimate_ned_m"], item["truth_ned_m"]
        if abs(math.hypot(estimate[0] - truth_pose[0], estimate[1] - truth_pose[1]) - item["error_horizontal_m"]) > 1e-9:
            raise Mismatch(f"{label}: a horizontal error does not reproduce from its sample")
        if abs(abs(estimate[2] - truth_pose[2]) - item["error_vertical_m"]) > 1e-9:
            raise Mismatch(f"{label}: a vertical error does not reproduce from its sample")
    if len(samples) != truth["joined_samples"] or truth["scored_publications"] != truth["joined_samples"] + truth["unjoined"]:
        raise Mismatch(f"{label}: sample counts in truth-comparison.json disagree")
    recomputed = {
        "p95h": percentile(horizontal, 95.0),
        "p95v": percentile(vertical, 95.0),
        "maxh": max(horizontal),
        "maxv": max(vertical),
    }
    for key, value in (("p95h", truth["p95_horizontal_error_m"]), ("p95v", truth["p95_vertical_error_m"]),
                       ("maxh", truth["max_horizontal_error_m"]), ("maxv", truth["max_vertical_error_m"])):
        if f"{recomputed[key]:.3f}" != f"{value:.3f}":
            raise Mismatch(f"{label}: recomputed {key} {recomputed[key]:.4f} against recorded {value:.4f}")

    return {
        "code_revision": receipt["code_revision"],
        "table1": [f"{e1[0]} ({e1[1]})", e1[2], e1[4], e1[3], e1[5]],
        "table2": [f13[0], f13[1], f2[0], h1[0], f"{h3[0]} / {h3[1]}", g4[0], f"{end[0]} / {end[1]}"],
    }


def readme_tables() -> dict[str, dict[str, list[str]]]:
    """The results tables of README.md: {table key: {row label: cells}}."""
    lines = README.read_text(encoding="utf-8").splitlines()
    tables: dict[str, dict[str, list[str]]] = {}
    index = 0
    while index < len(lines) - 1:
        header, ruler = lines[index], lines[index + 1]
        if header.startswith("|") and ruler.startswith("| ---"):
            key = TABLE1_KEY if TABLE1_KEY in header else TABLE2_KEY if TABLE2_KEY in header else None
            if key is not None:
                if key in tables:
                    raise Mismatch(f"README.md has two tables keyed {key!r}")
                tables[key] = {}
                row = index + 2
                while row < len(lines) and lines[row].startswith("|"):
                    cells = [cell.strip() for cell in lines[row].strip().strip("|").split("|")]
                    tables[key][cells[0]] = cells[1:]
                    row += 1
                index = row
                continue
        index += 1
    if set(tables) != {TABLE1_KEY, TABLE2_KEY}:
        raise Mismatch(f"README.md results tables not found; saw {sorted(tables)}")
    return tables


def main() -> int:
    failures = 0
    try:
        tables = readme_tables()
        runs = {label: read_run(label) for label in RUNS}
        for label, run in runs.items():
            for key in (TABLE1_KEY, TABLE2_KEY):
                expected = run["table1"] if key == TABLE1_KEY else run["table2"]
                if tables[key].get(label) != expected:
                    raise Mismatch(f"README {label}: {tables[key].get(label)} against receipts {expected}")
            print(f"{label}: {run['code_revision'][:7]}{'-dirty' if run['code_revision'].endswith('-dirty') else ''} "
                  f"gate pass, {len(run['table1']) + len(run['table2'])} table cells match the receipts")
        bounds1 = tables[TABLE1_KEY].get("bound")
        bounds2 = tables[TABLE2_KEY].get("bound")
        manifest = load_json(RESULTS / RUNS["C1"] / "manifest.json")
        tolerance = load_json(RESULTS / RUNS["C1"] / "run-a" / "end-state.json")["tolerance_deg"]
        b = manifest["bounds"]
        want1 = ["", f"{b['error_p95_horizontal_m']:.2f}", f"{b['error_max_horizontal_m']:.2f}",
                 f"{b['error_p95_vertical_m']:.2f}", f"{b['error_max_vertical_m']:.2f}"]
        want2 = ["", f"{b['max_publish_gap_ms'] / 1000:.3f}", f"{b['published_state_age_max_ms'] / 1000:.3f}",
                 f"{b['valid_fraction_min']:.2f}", f"{b['disagreement_p95_m']:.2f} / {b['disagreement_max_m']:.2f}",
                 "", f"{tolerance:.1f}"]
        if bounds1 != want1 or bounds2 != want2:
            raise Mismatch(f"README bound rows {bounds1} {bounds2} against manifest {want1} {want2}")
        labels = [label for label in tables[TABLE1_KEY] if label != "bound"]
        if labels != list(RUNS) or [l for l in tables[TABLE2_KEY] if l != "bound"] != list(RUNS):
            raise Mismatch("README rows are not C1, C2, C3, C4b in order")
    except Mismatch as error:
        failures += 1
        print(f"MISMATCH: {error}")
    if failures:
        print("FAILED")
        return 1
    print("OK: every number in the README results tables comes from the receipts under results/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
