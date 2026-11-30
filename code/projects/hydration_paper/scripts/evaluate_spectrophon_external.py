#!/usr/bin/env python3
"""Evaluate deterministic mass-balance execution on the SpectroPhon dataset.

The public workbook is parsed by labels rather than fixed row offsets. The
derived output contains only study-local case identifiers and the numeric
fields required for this experiment.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

from openpyxl import load_workbook


PAPER_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PAPER_ROOT.parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from projects.general_nutrition_agent.engine import inference_agent as engine


DEFAULT_INPUT = (
    PAPER_ROOT / "data" / "external_spectrophon" / "hydrometer_subject_no_id.xlsx"
)
DEFAULT_OUTPUT_DIR = PAPER_ROOT / "experiments" / "spectrophon_external"
RULES_PATH = PAPER_ROOT / "knowledge_base" / "hydration_runtime_rule_index.json"
EXPECTED_SHA256 = "479a34372203db550fa9d8b55c1ba7f0fe9dbaa88cb870072ea477db4a123ea3"
SOURCE_DOI = "10.17632/jt22782wjh.1"
EXERCISE_DURATION_H = 1.5
ABSOLUTE_TOLERANCE_L = 0.001


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def as_number(value: object, label: str, case_id: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{case_id}: {label} is Boolean")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{case_id}: {label} is not numeric: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"{case_id}: {label} is not finite")
    return number


def find_row(sheet, start: int, end: int, column: int, label: str) -> int:
    wanted = label.casefold()
    rows = [
        row
        for row in range(start, end + 1)
        if str(sheet.cell(row, column).value or "").strip().casefold() == wanted
    ]
    if len(rows) != 1:
        raise ValueError(
            f"rows {start}-{end}: expected one {label!r} label in column {column}; "
            f"found {len(rows)}"
        )
    return rows[0]


def load_records(path: Path) -> list[dict[str, float | str]]:
    workbook = load_workbook(path, data_only=True, read_only=False)
    if workbook.sheetnames != ["Subject data"]:
        raise ValueError(f"Unexpected worksheet set: {workbook.sheetnames}")
    sheet = workbook["Subject data"]
    starts = [
        row
        for row in range(1, sheet.max_row + 1)
        if str(sheet.cell(row, 1).value or "").startswith("Subject no.")
    ]
    if not starts:
        raise ValueError("No subject blocks found")

    records: list[dict[str, float | str]] = []
    for position, start in enumerate(starts):
        end = starts[position + 1] - 1 if position + 1 < len(starts) else sheet.max_row
        case_id = f"SP-{position + 1:03d}"
        initial_row = find_row(sheet, start, end, 1, "initial")
        final_row = find_row(sheet, start, end, 1, "final")
        reference_label_row = find_row(sheet, start, end, 6, "total weight loss")

        pre_mass_kg = as_number(sheet.cell(initial_row, 5).value, "initial mean mass", case_id)
        post_mass_kg = as_number(sheet.cell(final_row, 5).value, "final mean mass", case_id)
        water_initial_ml = as_number(
            sheet.cell(initial_row, 10).value, "initial water reading", case_id
        )
        water_final_ml = as_number(
            sheet.cell(final_row, 10).value, "final water reading", case_id
        )
        reference_loss_l = as_number(
            sheet.cell(reference_label_row + 1, 6).value,
            "deposited total weight loss",
            case_id,
        )
        fluid_intake_l = (water_initial_ml - water_final_ml) / 1000.0
        if pre_mass_kg <= 0 or post_mass_kg <= 0:
            raise ValueError(f"{case_id}: body mass must be positive")
        if fluid_intake_l < 0 or reference_loss_l < 0:
            raise ValueError(f"{case_id}: negative intake or reference loss")

        # The deposited reference equals mass change plus recorded water intake;
        # the workbook has no separate urine-output field for this protocol.
        reconstructed_reference_l = pre_mass_kg - post_mass_kg + fluid_intake_l
        if not math.isclose(reference_loss_l, reconstructed_reference_l, abs_tol=1e-9):
            raise ValueError(
                f"{case_id}: deposited reference does not match the documented workbook fields"
            )

        records.append(
            {
                "case_id": case_id,
                "pre_mass_kg": pre_mass_kg,
                "post_mass_kg": post_mass_kg,
                "fluid_intake_l": fluid_intake_l,
                "exercise_duration_h": EXERCISE_DURATION_H,
                "source_reference_sweat_loss_l": reference_loss_l,
            }
        )
    return records


def state_value(result: dict, name: str) -> float:
    entry = result.get("state", {}).get(name)
    if not isinstance(entry, dict) or not isinstance(entry.get("value"), (int, float)):
        raise ValueError(f"Engine did not produce numeric {name}")
    return float(entry["value"])


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if total <= 0:
        raise ValueError("Wilson interval requires at least one observation")
    proportion = successes / total
    denominator = 1 + z * z / total
    centre = (proportion + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    ) / denominator
    return centre - margin, centre + margin


def evaluate(records: list[dict[str, float | str]]) -> tuple[list[dict[str, object]], dict]:
    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    rows: list[dict[str, object]] = []
    for record in records:
        extracted = {
            "phase": "during_exercise",
            "pre_mass_kg": record["pre_mass_kg"],
            "post_mass_kg": record["post_mass_kg"],
            "fluid_intake_l": record["fluid_intake_l"],
            # This zero reproduces the deposited reference equation; it is not
            # an assertion that urine output was independently measured.
            "urine_output_l": 0.0,
            "exercise_duration_min": EXERCISE_DURATION_H * 60,
            "sweat_rate_requested": True,
        }
        result = engine.infer_structured(
            "Compute measured sweat loss and sweat rate from the supplied fields.",
            extracted,
            rules_override=rules,
        )
        engine_loss_l = state_value(result, "whole_body_sweat_loss_l")
        engine_rate_l_h = state_value(result, "whole_body_sweat_rate_l_h")
        reference_loss_l = float(record["source_reference_sweat_loss_l"])
        reference_rate_l_h = reference_loss_l / EXERCISE_DURATION_H
        loss_error_l = engine_loss_l - reference_loss_l
        rate_error_l_h = engine_rate_l_h - reference_rate_l_h
        rows.append(
            {
                **record,
                "urine_output_l_for_reference_reproduction": 0.0,
                "engine_sweat_loss_l": engine_loss_l,
                "engine_sweat_rate_l_h": engine_rate_l_h,
                "reference_sweat_rate_l_h": round(reference_rate_l_h, 9),
                "sweat_loss_error_l": round(loss_error_l, 9),
                "sweat_rate_error_l_h": round(rate_error_l_h, 9),
                "sweat_loss_within_0_001_l": abs(loss_error_l) <= ABSOLUTE_TOLERANCE_L,
                "sweat_rate_within_0_001_l_h": abs(rate_error_l_h) <= ABSOLUTE_TOLERANCE_L,
                "mass_balance_rule_activated": "HYE-004" in result["activated_rule_ids"],
                "sweat_rate_rule_activated": "HYE-005" in result["activated_rule_ids"],
            }
        )

    count = len(rows)
    loss_successes = sum(bool(row["sweat_loss_within_0_001_l"]) for row in rows)
    rate_successes = sum(bool(row["sweat_rate_within_0_001_l_h"]) for row in rows)
    loss_ci = wilson_interval(loss_successes, count)
    rate_ci = wilson_interval(rate_successes, count)
    summary = {
        "dataset": "SpectroPhon DBM Subject Data",
        "source_doi": SOURCE_DOI,
        "source_sha256": EXPECTED_SHA256,
        "repository_description_subjects": 240,
        "workbook_subject_blocks": count,
        "analysis_unit": "one final observation per workbook subject block",
        "eligible_records": count,
        "excluded_records": 0,
        "exercise_duration_h": EXERCISE_DURATION_H,
        "reference_definition": (
            "deposited total weight loss: initial mean mass minus final mean mass "
            "plus recorded water consumed"
        ),
        "urine_output_handling": (
            "set to 0 only to reproduce the deposited workbook equation because "
            "the workbook does not provide a separate urine-output field"
        ),
        "absolute_tolerance_l_or_l_h": ABSOLUTE_TOLERANCE_L,
        "sweat_loss_within_tolerance_n": loss_successes,
        "sweat_loss_within_tolerance_rate": loss_successes / count,
        "sweat_loss_rate_wilson_95_ci": [round(loss_ci[0], 6), round(loss_ci[1], 6)],
        "sweat_loss_mae_l": sum(abs(float(row["sweat_loss_error_l"])) for row in rows) / count,
        "sweat_loss_max_abs_error_l": max(abs(float(row["sweat_loss_error_l"])) for row in rows),
        "sweat_rate_within_tolerance_n": rate_successes,
        "sweat_rate_within_tolerance_rate": rate_successes / count,
        "sweat_rate_wilson_95_ci": [round(rate_ci[0], 6), round(rate_ci[1], 6)],
        "sweat_rate_mae_l_h": sum(abs(float(row["sweat_rate_error_l_h"])) for row in rows) / count,
        "sweat_rate_max_abs_error_l_h": max(abs(float(row["sweat_rate_error_l_h"])) for row in rows),
        "mass_balance_rule_activation_n": sum(bool(row["mass_balance_rule_activated"]) for row in rows),
        "sweat_rate_rule_activation_n": sum(bool(row["sweat_rate_rule_activated"]) for row in rows),
        "interpretation_boundary": (
            "external arithmetic-conformance evidence; not end-to-end natural-language, "
            "clinical-accuracy, device-validation, or outcome evidence"
        ),
    }
    return rows, summary


def write_outputs(output_dir: Path, rows: list[dict[str, object]], summary: dict) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    row_path = output_dir / "spectrophon_external_results.csv"
    summary_path = output_dir / "spectrophon_external_summary.json"
    with row_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(f"Wrote {len(rows)} de-identified derived rows to {row_path}")
    print(f"Wrote summary to {summary_path}")


def main() -> None:
    args = parse_args()
    actual_hash = sha256(args.input)
    if actual_hash != EXPECTED_SHA256:
        raise ValueError(
            f"Source-file SHA-256 mismatch: expected {EXPECTED_SHA256}, received {actual_hash}"
        )
    records = load_records(args.input)
    rows, summary = evaluate(records)
    write_outputs(args.output_dir, rows, summary)


if __name__ == "__main__":
    main()
