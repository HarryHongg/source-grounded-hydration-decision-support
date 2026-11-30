#!/usr/bin/env python3
"""Evaluate parser-fixed Rule-ID and calculation conformance.

One record per case and executor is scored. Schema failures remain in the
denominator and receive zero Rule-ID and calculation credit.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parents[1]
EXECUTORS = ("generative", "symbolic")


def split_values(value):
    return {part.strip() for part in re.split(r"[,;|\n]", str(value or "")) if part.strip()}


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def schema_valid(record):
    if not isinstance(record, dict) or set(record) != {
        "activated_rule_ids", "computed_values", "actions", "missing_inputs"
    }:
        return False
    if not isinstance(record["activated_rule_ids"], list) or not all(
        isinstance(value, str) for value in record["activated_rule_ids"]
    ):
        return False
    if not isinstance(record["computed_values"], dict):
        return False
    if not all(
        isinstance(value, dict)
        and set(value) == {"value", "unit"}
        and isinstance(value["unit"], str)
        for value in record["computed_values"].values()
    ):
        return False
    if not isinstance(record["actions"], list) or not all(
        isinstance(value, dict)
        and set(value) == {"effect", "message"}
        and value["effect"] in {"INFO", "ALLOW", "WARN", "BLOCK"}
        and isinstance(value["message"], str)
        for value in record["actions"]
    ):
        return False
    return isinstance(record["missing_inputs"], list) and all(
        isinstance(value, str) for value in record["missing_inputs"]
    )


def main():
    args = arguments()
    case_sheet = load_workbook(args.cases, data_only=True).active
    case_headers = [cell.value for cell in case_sheet[1]]
    gold = {
        str(item["Case ID"]): item
        for row in case_sheet.iter_rows(min_row=2, values_only=True)
        for item in [dict(zip(case_headers, row))]
    }

    workbook = load_workbook(args.input, data_only=True)
    sheet = workbook["Isolation"]
    headers = [cell.value for cell in sheet[1]]
    rows = [dict(zip(headers, row)) for row in sheet.iter_rows(min_row=2, values_only=True)]
    indexed = {(str(row["Case ID"]), str(row["System"])): row for row in rows}

    detail = []
    for case_id in sorted(gold):
        expected_rules = split_values(gold[case_id]["Expected rule IDs"])
        expected_values = json.loads(gold[case_id].get("Scored computed variables JSON") or "{}")
        for executor in EXECUTORS:
            row = indexed.get((case_id, executor + "_raw"), {})
            try:
                record = json.loads(row.get("Execution record JSON") or "")
            except Exception:
                record = None
            valid = schema_valid(record) and row.get("Status") == "completed"
            actual_rules = set(record["activated_rule_ids"]) if valid else set()
            true_positive = len(expected_rules & actual_rules)
            precision = true_positive / len(actual_rules) if actual_rules else (1 if not expected_rules else 0)
            recall = true_positive / len(expected_rules) if expected_rules else (1 if not actual_rules else 0)
            f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
            actual_values = record["computed_values"] if valid else {}
            matched = 0
            for name, expected in expected_values.items():
                found = actual_values.get(name, {}).get("value")
                if isinstance(expected, (int, float)) and isinstance(found, (int, float)):
                    matched += abs(expected - found) <= max(0.01, abs(expected) * 0.005)
                else:
                    matched += found == expected
            detail.append({
                "Case ID": case_id,
                "Executor": executor,
                "Schema valid": valid,
                "Status": row.get("Status") or "missing",
                "Rule precision": precision,
                "Rule recall": recall,
                "Rule F1": f1,
                "Computed values matched": matched,
                "Expected computed values": len(expected_values),
                "All expected computations matched": bool(valid and matched == len(expected_values)),
            })

    output = Workbook()
    detail_sheet = output.active
    detail_sheet.title = "Detail"
    detail_sheet.append(list(detail[0]))
    for item in detail:
        detail_sheet.append(list(item.values()))
    summary = output.create_sheet("Summary")
    summary.append([
        "Executor", "Cases", "Schema-valid records", "Mean per-case Rule-ID F1",
        "Task-relevant values matched", "Calculation cases fully matched",
    ])
    grouped = defaultdict(list)
    for item in detail:
        grouped[item["Executor"]].append(item)
    for executor in EXECUTORS:
        group = grouped[executor]
        calculations = [item for item in group if item["Expected computed values"] > 0]
        summary.append([
            executor,
            len(group),
            f"{sum(item['Schema valid'] for item in group)}/{len(group)}",
            sum(item["Rule F1"] for item in group) / len(group),
            f"{sum(item['Computed values matched'] for item in calculations)}/{sum(item['Expected computed values'] for item in calculations)}",
            f"{sum(item['All expected computations matched'] for item in calculations)}/{len(calculations)}",
        ])
    metadata = output.create_sheet("Experiment Metadata")
    metadata.append(["Field", "Value"])
    metadata.append(["Evaluation scope", "Parser-fixed Rule-ID and calculation conformance"])
    metadata.append(["Schema failure handling", "Retained in denominator with zero scoring credit"])
    metadata.append(["Validator outputs", "Excluded from this executor-level evaluation"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)
    print(f"Wrote {len(detail)} executor-case rows to {args.output}.")


if __name__ == "__main__":
    main()
