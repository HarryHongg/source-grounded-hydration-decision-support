#!/usr/bin/env python3
"""Reproduce the measurement-derived body-mass analysis reported in the manuscript."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "dehydration_estimation.csv"
DEFAULT_OUTPUT_DIR = ROOT / "experiments" / "measurement_derived"
MASS_COLUMN = "weight measured using Kern DE 150K2D [kg]"
FLAG_THRESHOLD_PCT = 2.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def analyze(
    rows: list[dict[str, str]], input_path: Path
) -> tuple[list[dict[str, object]], dict[str, object]]:
    try:
        input_label = str(input_path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        input_label = str(input_path)
    by_participant: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_participant[int(row["id"])].append(row)

    output_rows: list[dict[str, object]] = []
    first_flag_intervals: dict[int, int] = {}
    final_percentages: list[float] = []

    for participant_id in sorted(by_participant):
        participant_rows = sorted(
            by_participant[participant_id], key=lambda row: int(row["running interval"])
        )
        baseline_rows = [row for row in participant_rows if int(row["running interval"]) == 0]
        if len(baseline_rows) != 1:
            raise ValueError(f"Participant {participant_id} must have exactly one interval-0 row")

        baseline_mass = float(baseline_rows[0][MASS_COLUMN])
        post_rows = [row for row in participant_rows if int(row["running interval"]) > 0]
        if len(post_rows) != 8:
            raise ValueError(f"Participant {participant_id} must have eight post-baseline rows")

        for row in post_rows:
            interval = int(row["running interval"])
            measured_mass = float(row[MASS_COLUMN])
            body_mass_loss_kg = baseline_mass - measured_mass
            body_mass_loss_pct = body_mass_loss_kg / baseline_mass * 100.0
            review_flag = body_mass_loss_pct >= FLAG_THRESHOLD_PCT
            if review_flag and participant_id not in first_flag_intervals:
                first_flag_intervals[participant_id] = interval
            if interval == 8:
                final_percentages.append(body_mass_loss_pct)

            output_rows.append(
                {
                    "participant_id": participant_id,
                    "running_interval": interval,
                    "baseline_mass_kg": round(baseline_mass, 6),
                    "measured_mass_kg": round(measured_mass, 6),
                    "body_mass_loss_kg": round(body_mass_loss_kg, 6),
                    "body_mass_loss_pct": round(body_mass_loss_pct, 6),
                    "review_flag_at_or_above_2_pct": review_flag,
                }
            )

    flagged = sum(bool(row["review_flag_at_or_above_2_pct"]) for row in output_rows)
    summary = {
        "input_file": input_label,
        "mass_measurement_column": MASS_COLUMN,
        "participants": len(by_participant),
        "post_baseline_records": len(output_rows),
        "review_flag_threshold_pct": FLAG_THRESHOLD_PCT,
        "flagged_records": flagged,
        "unflagged_records": len(output_rows) - flagged,
        "participants_flagged_by_final_interval": len(first_flag_intervals),
        "first_flag_interval_by_participant": {
            str(key): value for key, value in sorted(first_flag_intervals.items())
        },
        "final_interval_body_mass_loss_pct_min": round(min(final_percentages), 6),
        "final_interval_body_mass_loss_pct_max": round(max(final_percentages), 6),
        "final_interval_body_mass_loss_pct_mean": round(
            sum(final_percentages) / len(final_percentages), 6
        ),
    }
    return output_rows, summary


def write_outputs(
    output_dir: Path, output_rows: list[dict[str, object]], summary: dict[str, object]
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    row_path = output_dir / "measurement_derived_results.csv"
    summary_path = output_dir / "measurement_derived_summary.json"

    with row_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)

    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    print(f"Wrote {len(output_rows)} rows to {row_path}")
    print(f"Wrote summary to {summary_path}")


def main() -> None:
    args = parse_args()
    rows = load_rows(args.input)
    output_rows, summary = analyze(rows, args.input)
    write_outputs(args.output_dir, output_rows, summary)


if __name__ == "__main__":
    main()
