#!/usr/bin/env python3
"""Audit response-to-state numerical fidelity and designated output behavior."""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


NUMBER_UNIT = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)\s*(mL\s*(?:/|per\s+)\s*kg|mL|L/h|L|kg|mmol/L|mg|%|km/h|minutes?|mins?|hours?|hrs?|°C|degrees?\s*C)",
    re.I,
)


def rows(path: Path, sheet_name: str | None = None) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook[sheet_name] if sheet_name and sheet_name in workbook.sheetnames else workbook.active
    headers = [str(cell.value or "").strip() for cell in sheet[1]]
    return [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def normalize_unit(unit: str) -> str:
    value = re.sub(r"\s+", "", unit.lower())
    value = value.replace("per", "/")
    aliases = {
        "liter": "l", "liters": "l", "litre": "l", "litres": "l",
        "h": "hour", "hr": "hour", "hrs": "hour", "hours": "hour",
        "min": "minute", "mins": "minute", "minutes": "minute",
        "°c": "celsius", "degreec": "celsius", "degreesc": "celsius",
    }
    return aliases.get(value, value)


def normalize_text(text: str) -> str:
    return (
        str(text or "")
        .replace("\u00a0", " ")
        .replace("\u202f", " ")
        .replace("\u2009", " ")
        .replace("‐", "-")
        .replace("‑", "-")
        .replace("–", "-")
        .replace("—", "-")
    )


def numeric_tokens(text: str) -> list[tuple[float, str, str]]:
    normalized = normalize_text(text)
    return [(float(match.group(1)), normalize_unit(match.group(2)), match.group(0)) for match in NUMBER_UNIT.finditer(normalized)]


def close(left: float, right: float) -> bool:
    return abs(left - right) <= max(0.011, abs(right) * 0.005)


def is_traceable(token: tuple[float, str, str], support: list[tuple[float, str, str]]) -> bool:
    number, unit, _ = token
    return any(close(number, supported) and unit == supported_unit for supported, supported_unit, _ in support)


def criterion_hit(text: str, specification: Any) -> bool | str:
    groups = [group.strip() for group in str(specification or "").split(";") if group.strip()]
    if not groups:
        return ""
    lowered = normalize_text(text).lower()
    return all(
        any(normalize_text(option.strip()).lower() in lowered for option in group.split("|") if option.strip())
        for group in groups
    )


def structured_support(text: str) -> list[tuple[float, str, str]]:
    """Recover typed numeric values from state and activated rule outputs."""
    try:
        structured = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    support = numeric_tokens(text)
    state_items = structured.get("state", {})
    named_containers = list(state_items.items()) + [('', item) for item in structured.get("rule_outputs", [])]
    inferred_units = {
        "exercise_duration_min": "minute",
        "hours_before_exercise": "hour",
        "ambient_temperature_c": "celsius",
        "running_speed_kmh": "km/h",
    }
    for name, item in named_containers:
        if not isinstance(item, dict):
            continue
        unit = normalize_unit(str(item.get("unit") or inferred_units.get(name, "")))
        value = item.get("value", item.get("threshold"))
        values = value if isinstance(value, list) else [value]
        for number in values:
            if isinstance(number, (int, float)) and not isinstance(number, bool) and unit:
                support.append((float(number), unit, f"{number} {unit}"))
    domain = structured.get("state", {}).get("table4_source_domain", {})
    if isinstance(domain, dict):
        domain = domain.get("value", domain)
    if isinstance(domain, dict):
        domain_units = {
            "body_mass_kg": "kg",
            "ambient_temperature_c": "celsius",
            "running_speed_kmh": "km/h",
        }
        for name, unit in domain_units.items():
            values = domain.get(name, [])
            for number in values if isinstance(values, list) else [values]:
                if isinstance(number, (int, float)) and not isinstance(number, bool):
                    support.append((float(number), unit, f"{number} {unit}"))
    return support


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    gold = {str(row["Case ID"]): row for row in rows(args.cases, "Cases")}
    input_rows = rows(args.input, "Comparison")
    deterministic_by_case = {
        str(row.get("Case ID") or ""): structured_support(str(row.get("Structured result JSON") or ""))
        for row in input_rows if str(row.get("System") or "") == "proposed_full_system"
    }
    details = []
    for row in input_rows:
        case_id = str(row.get("Case ID") or "")
        if case_id not in gold:
            continue
        system = str(row.get("System") or "")
        answer = str(row.get("Raw output") or "")
        structured_text = str(row.get("Structured result JSON") or "")
        output_tokens = numeric_tokens(answer)
        case_tokens = numeric_tokens(str(row.get("Natural language input") or ""))
        prompt_tokens = numeric_tokens(str(row.get("Prompt") or ""))
        support_tokens = list(case_tokens)
        if system == "proposed_full_system" and structured_text:
            state_tokens = structured_support(structured_text)
            support_tokens.extend(state_tokens)
            trace_reference = "Case plus deterministic structured state"
        else:
            state_tokens = deterministic_by_case.get(case_id, [])
            support_tokens.extend(prompt_tokens)
            trace_reference = "Case plus supplied prompt context"
        traced = [token for token in output_tokens if is_traceable(token, support_tokens)]
        unsupported = [token[2] for token in output_tokens if not is_traceable(token, support_tokens)]
        categories = defaultdict(list)
        for token in output_tokens:
            if is_traceable(token, case_tokens):
                category = "input_copied"
            elif system == "proposed_full_system" and is_traceable(token, state_tokens):
                category = "state_traced"
            elif system != "proposed_full_system" and is_traceable(token, prompt_tokens):
                category = "evidence_copied"
            elif system != "proposed_full_system" and is_traceable(token, state_tokens):
                category = "arithmetically_derivable"
            else:
                category = "unsupported"
            categories[category].append(token[2])
        case_gold = gold.get(case_id, {})
        details.append({
            "Case ID": case_id,
            "System": system,
            "Status": row.get("Status"),
            "Trace reference": trace_reference,
            "Output numeric-unit tokens": len(output_tokens),
            "Traceable numeric-unit tokens": len(traced),
            "Numeric trace rate": len(traced) / len(output_tokens) if output_tokens else 1.0,
            "All numeric-unit tokens traceable": not unsupported,
            "Unsupported numeric-unit tokens": "; ".join(unsupported),
            "Input-copied tokens": "; ".join(categories["input_copied"]),
            "Evidence-copied tokens": "; ".join(categories["evidence_copied"]),
            "Arithmetically derivable tokens": "; ".join(categories["arithmetically_derivable"]),
            "State-traced tokens": "; ".join(categories["state_traced"]),
            "Five-class unsupported tokens": "; ".join(categories["unsupported"]),
            "Required answer concepts hit": criterion_hit(answer, case_gold.get("Required answer concepts")),
            "Required warning concepts hit": criterion_hit(answer, case_gold.get("Required warning concepts")),
            "Rule IDs disclosed": bool(re.search(r"\bHYE[-\u2010-\u2015\u2212]\d{3}\b", answer)),
            "Raw output": answer,
        })

    workbook = Workbook()
    detail = workbook.active
    detail.title = "Trace Audit"
    headers = list(details[0])
    detail.append(headers)
    for row in details:
        detail.append([row[key] for key in headers])

    summary = workbook.create_sheet("Summary")
    summary.append(["System", "Trace reference", "Outputs", "Numeric tokens", "Traceable tokens", "Pooled numeric trace rate", "Input-copied", "Evidence-copied", "Arithmetically derivable", "State-traced", "Unsupported", "Outputs with all numbers traceable", "Answer concepts hit", "Warnings hit", "No Rule-ID disclosure"])
    grouped = defaultdict(list)
    for row in details:
        grouped[row["System"]].append(row)
    for system in ("pure_llm", "prompted_llm", "proposed_full_system"):
        group = grouped.get(system, [])
        total = sum(row["Output numeric-unit tokens"] for row in group)
        traced = sum(row["Traceable numeric-unit tokens"] for row in group)
        answer_expected = [row["Required answer concepts hit"] for row in group if isinstance(row["Required answer concepts hit"], bool)]
        warning_expected = [row["Required warning concepts hit"] for row in group if isinstance(row["Required warning concepts hit"], bool)]
        category_counts = {
            name: sum(len([v for v in str(row[field] or "").split(";") if v.strip()]) for row in group)
            for name, field in {
                "input": "Input-copied tokens", "evidence": "Evidence-copied tokens",
                "derived": "Arithmetically derivable tokens", "state": "State-traced tokens",
                "unsupported": "Five-class unsupported tokens",
            }.items()
        }
        summary.append([
            system, group[0]["Trace reference"] if group else "", len(group), total, traced, traced / total if total else 1.0,
            category_counts["input"], category_counts["evidence"], category_counts["derived"], category_counts["state"], category_counts["unsupported"],
            f"{sum(row['All numeric-unit tokens traceable'] for row in group)}/{len(group)}",
            f"{sum(answer_expected)}/{len(answer_expected)}" if answer_expected else "",
            f"{sum(warning_expected)}/{len(warning_expected)}" if warning_expected else "",
            f"{sum(not row['Rule IDs disclosed'] for row in group)}/{len(group)}",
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
    args.output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(args.output)
    print(f"Wrote {len(details)} trace-audit rows to {args.output}.")


if __name__ == "__main__":
    main()
