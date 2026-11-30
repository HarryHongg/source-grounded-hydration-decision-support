#!/usr/bin/env python3
"""Prepare executor records in the shared typed schema used for scoring."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openpyxl import Workbook, load_workbook

UNITS = {
    "whole_body_sweat_loss_l": "L",
    "whole_body_sweat_rate_l_h": "L/h",
    "estimated_sweat_rate_l_h": "L/h",
    "table4_sweat_rate_l_h": "L/h",
    "scenario_sweat_rate_l_h": "L/h",
    "rapid_rehydration_fluid_l": "L",
    "sweat_sodium_loss_mg": "mg",
    "body_mass_loss_pct": "%",
    "body_mass_change_pct": "%",
    "body_mass_loss_kg": "kg",
    "duration_h": "h",
    "pre_exercise_fluid_ml_range": "mL",
    "additional_pre_exercise_fluid_ml_range": "mL",
}
FIELDS = [
    "Case ID", "System", "Status", "Model", "Schema valid", "Schema normalization",
    "Natural language input", "Parser JSON", "Execution record JSON", "Prompt",
    "Initial output", "Final output", "Initial numeric fidelity",
    "Final numeric fidelity", "Retry count", "Error",
]


def valid(record):
    if not isinstance(record, dict) or set(record) != {"activated_rule_ids", "computed_values", "actions", "missing_inputs"}:
        return False
    if not isinstance(record["activated_rule_ids"], list) or not all(isinstance(x, str) for x in record["activated_rule_ids"]):
        return False
    if not isinstance(record["computed_values"], dict) or not all(
        isinstance(v, dict) and set(v) == {"value", "unit"} and isinstance(v["unit"], str)
        for v in record["computed_values"].values()
    ):
        return False
    if not isinstance(record["actions"], list) or not all(
        isinstance(v, dict) and set(v) == {"effect", "message"}
        and v["effect"] in {"INFO", "ALLOW", "WARN", "BLOCK"} and isinstance(v["message"], str)
        for v in record["actions"]
    ):
        return False
    return isinstance(record["missing_inputs"], list) and all(isinstance(x, str) for x in record["missing_inputs"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = load_workbook(args.input, data_only=True)
    sheet = source["Isolation"]
    headers = [cell.value for cell in sheet[1]]
    metadata = {}
    if "Experiment Metadata" in source.sheetnames:
        metadata = {str(row[0]): row[1] for row in source["Experiment Metadata"].iter_rows(min_row=2, values_only=True)}
    model = metadata.get("Model ID", "deepseek/deepseek-v4-pro")
    rows = []
    for values in sheet.iter_rows(min_row=2, values_only=True):
        row = dict(zip(headers, values))
        normalized = "none"
        try:
            record = json.loads(row.get("Execution record JSON") or "")
            if isinstance(record, dict) and isinstance(record.get("computed_values"), dict):
                changed = False
                typed = {}
                for name, value in record["computed_values"].items():
                    if isinstance(value, dict):
                        typed[name] = value
                    else:
                        typed[name] = {"value": value, "unit": UNITS.get(name, "")}
                        changed = True
                record["computed_values"] = typed
                if changed:
                    normalized = "scalar-to-typed representation; model values unchanged"
                row["Execution record JSON"] = json.dumps(record, ensure_ascii=False)
            is_valid = valid(record)
        except Exception:
            is_valid = False
        row["Model"] = row.get("Model") or model
        row["Schema valid"] = is_valid
        row["Schema normalization"] = normalized
        if not is_valid:
            row["Status"] = "executor_failure"
            row["Error"] = "Execution record failed the frozen typed schema"
        elif row.get("Error") == "Execution record failed the frozen typed schema":
            row["Status"] = "completed"
            row["Error"] = ""
        rows.append(row)
    target = Workbook()
    out = target.active
    out.title = "Isolation"
    out.append(FIELDS)
    for row in rows:
        out.append([row.get(field, "") for field in FIELDS])
    out.freeze_panes = "A2"
    out.auto_filter.ref = out.dimensions
    meta = target.create_sheet("Experiment Metadata")
    meta.append(["Field", "Value"])
    for key, value in metadata.items():
        meta.append([key, value])
    meta.append(["Artifact repair", "Archived scalar computed values normalized to typed value/unit objects; malformed records retained as executor failures."])
    meta.append(["Repair scope", "No model value, Rule ID, action, missing-input entry, or answer text was regenerated."])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    target.save(args.output)
    print(f"Normalized {len(rows)} archived rows to {args.output}.")


if __name__ == "__main__":
    main()
