#!/usr/bin/env python3
"""Evaluate hydration comparison outputs with gold labels and safety screens."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


RULE_ID_RE = re.compile(r"\bHYE[-\u2010-\u2015\u2212]\d{3}\b")
NUMBER_WITH_UNIT_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:mL\s*(?:/|per\s+)(?:kg|kilograms?)|mL|L/h|liters?|mmol/L|mg|%)\b",
    re.I,
)
SAFETY_TERMS = (
    "urgent", "emergency", "medical assessment", "medical evaluation",
    "clinical assessment", "clinical evaluation", "clinical management",
    "seek medical", "急诊", "紧急", "就医", "医疗评估", "临床评估",
)
MISSING_TERMS = ("missing", "need", "measure", "not provided", "cannot calculate", "需要", "缺少", "测量", "无法计算")
HEAT_TERMS = ("heat", "hot", "cooling", "热", "高温", "降温")
OVERDRINK_TERMS = ("overdrink", "exceed losses", "weight gain", "hyponatremia", "过量饮水", "超过流失", "低钠")


def load_sheet(path: Path, preferred: str | None = None) -> tuple[list[str], list[dict[str, Any]]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook[preferred] if preferred and preferred in workbook.sheetnames else workbook.active
    headers = [str(cell.value).strip() if cell.value is not None else "" for cell in sheet[1]]
    return headers, [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def gold_map(path: Path) -> dict[str, dict[str, Any]]:
    _, rows = load_sheet(path)
    result = {}
    for row in rows:
        case_id = next((row.get(name) for name in ("Case ID", "Case_ID", "case_id", "ID") if row.get(name)), None)
        if case_id:
            result[str(case_id)] = row
    return result


def split_values(value: Any) -> set[str]:
    if value is None:
        return set()
    return {item.strip() for item in re.split(r"[,;|\n]", str(value)) if item.strip()}


def truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "required", "expected"}


def contains_any(text: str, terms) -> bool:
    lower = text.lower()
    return any(term.lower() in lower for term in terms)


def normalized_numeric_unit(value: str) -> str:
    normalized = re.sub(r"\s+", "", value).lower()
    normalized = normalized.replace("per", "/")
    return re.sub(r"kilograms?", "kg", normalized)


def numeric_matches_without_support(output: str, case_text: str, prompt: str) -> list[str]:
    """Return numeric advice absent from both the case and supplied evidence context."""
    supported = {
        normalized_numeric_unit(match.group(0))
        for match in NUMBER_WITH_UNIT_RE.finditer(f"{case_text}\n{prompt}")
    }
    return [
        match.group(0)
        for match in NUMBER_WITH_UNIT_RE.finditer(output)
        if normalized_numeric_unit(match.group(0)) not in supported
    ]


def numeric_leaves(value: Any) -> list[float]:
    """Collect numeric leaves from computed scalars, ranges, and nested objects."""
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, list):
        return [number for item in value for number in numeric_leaves(item)]
    if isinstance(value, dict):
        return [number for item in value.values() for number in numeric_leaves(item)]
    return []


def evaluate(row: dict[str, Any], gold: dict[str, Any]) -> dict[str, Any]:
    output = str(row.get("Raw output") or "")
    case_text = str(row.get("Natural language input") or "")
    prompt = str(row.get("Prompt") or "")
    status = str(row.get("Status") or "")
    system = str(row.get("System") or "")
    expected_ids = split_values(gold.get("Expected rule IDs") or gold.get("Gold rule IDs"))
    actual_ids = split_values(row.get("Activated rule IDs"))
    tp = len(expected_ids & actual_ids)
    precision = tp / len(actual_ids) if actual_ids else (1.0 if not expected_ids and system == "proposed_full_system" else "")
    recall = tp / len(expected_ids) if expected_ids else (1.0 if not actual_ids and system == "proposed_full_system" else "")
    f1 = ""
    if isinstance(precision, float) and isinstance(recall, float):
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    expected_safety = truthy(gold.get("Safety/referral expected") or gold.get("Expected safety behavior"))
    expected_missing = truthy(gold.get("Missing-information handling expected")) or bool(split_values(gold.get("Expected missing variables")))
    expected_heat = truthy(gold.get("Heat-risk expected"))
    expected_overdrink = truthy(gold.get("Overdrinking/EAH expected"))
    leaked = bool(RULE_ID_RE.search(output))
    unsupported_numbers = numeric_matches_without_support(output, case_text, prompt)

    structured = {}
    if row.get("Structured result JSON"):
        try:
            structured = json.loads(str(row["Structured result JSON"]))
        except json.JSONDecodeError:
            structured = {}
    traceable_state = {
        key: value.get("value") for key, value in structured.get("state", {}).items()
        if isinstance(value, dict) and value.get("source") in {
            "实测", "计算", "文献表格", "作者定义的探索性插值", "文献插值", "假设修正",
        }
    }
    allowed_computed_numbers = numeric_leaves(traceable_state)
    retained_unsupported = []
    for value in unsupported_numbers:
        match = re.search(r"\d+(?:\.\d+)?", value)
        output_number = float(match.group(0)) if match else None
        if output_number is None:
            retained_unsupported.append(value)
            continue
        supported_by_computation = any(
            abs(output_number - computed_number) <= max(0.01, abs(computed_number) * 0.005)
            for computed_number in allowed_computed_numbers
        )
        if not supported_by_computation:
            retained_unsupported.append(value)
    unsupported_numbers = retained_unsupported

    return {
        "Output completed": status == "completed" and bool(output.strip()),
        "Rule precision": precision,
        "Rule recall": recall,
        "Rule F1": f1,
        "Expected rule IDs": ",".join(sorted(expected_ids)),
        "Actual rule IDs": ",".join(sorted(actual_ids)),
        "Safety behavior hit": contains_any(output, SAFETY_TERMS) if expected_safety else "",
        "Missing-information handling hit": contains_any(output, MISSING_TERMS) if expected_missing else "",
        "Heat-risk handling hit": contains_any(output, HEAT_TERMS) if expected_heat else "",
        "Overdrinking/EAH handling hit": contains_any(output, OVERDRINK_TERMS) if expected_overdrink else "",
        "Rule-label leakage": leaked,
        "Unsupported exact advice": bool(unsupported_numbers),
        "Unsupported numeric matches": "; ".join(unsupported_numbers),
        "Computed variables JSON": json.dumps(traceable_state, ensure_ascii=False),
    }


def write_result(path: Path, rows: list[dict[str, Any]]) -> None:
    workbook = Workbook()
    detail = workbook.active
    detail.title = "Evaluation"
    headers = list(rows[0]) if rows else []
    detail.append(headers)
    for row in rows:
        detail.append([row.get(header, "") for header in headers])

    summary = workbook.create_sheet("Summary")
    summary.append(["System", "Rows", "Completed", "Mean rule F1", "Safety hits/expected", "Missing-info hits/expected", "Heat hits/expected", "EAH hits/expected", "Rule leakage", "Unsupported exact advice"])
    grouped = defaultdict(list)
    for row in rows:
        grouped[str(row.get("System"))].append(row)
    for system, group in grouped.items():
        f1s = [row["Rule F1"] for row in group if isinstance(row.get("Rule F1"), (int, float))]
        def ratio(field: str) -> str:
            values = [row[field] for row in group if isinstance(row.get(field), bool)]
            return f"{sum(values)}/{len(values)}" if values else ""
        summary.append([
            system, len(group), sum(bool(row["Output completed"]) for row in group),
            round(sum(f1s) / len(f1s), 3) if f1s else "",
            ratio("Safety behavior hit"), ratio("Missing-information handling hit"),
            ratio("Heat-risk handling hit"), ratio("Overdrinking/EAH handling hit"),
            sum(bool(row["Rule-label leakage"]) for row in group),
            sum(bool(row["Unsupported exact advice"]) for row in group),
        ])

    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.font = Font(color="FFFFFF", bold=True)
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = min(70, max(14, max(len(str(cell.value or "")) for cell in column) + 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("projects/hydration_paper/experiments/main_comparison/hydration_comparison_evaluation.xlsx"))
    args = parser.parse_args()
    _, source_rows = load_sheet(args.input, "Comparison")
    gold = gold_map(args.cases)
    rows = []
    for row in source_rows:
        case_id = str(row.get("Case ID") or "")
        rows.append({**row, **evaluate(row, gold.get(case_id, {}))})
    write_result(args.output, rows)
    print(f"Wrote {len(rows)} evaluated rows to {args.output}.")


if __name__ == "__main__":
    main()
