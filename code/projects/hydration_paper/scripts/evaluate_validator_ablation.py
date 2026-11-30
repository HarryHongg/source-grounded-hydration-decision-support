#!/usr/bin/env python3
"""Evaluate paired numeric-fidelity validator ablation outputs."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PAPER_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PAPER_ROOT.parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from projects.hydration_paper.scripts.evaluate_current_trace_fidelity import (
    is_traceable,
    numeric_tokens,
    structured_support,
)


DEFAULT_INPUT = PAPER_ROOT / "experiments" / "validator_ablation" / "validator_ablation_outputs.xlsx"
DEFAULT_OUTPUT = PAPER_ROOT / "experiments" / "validator_ablation" / "validator_ablation_evaluation.xlsx"
SYSTEM_ORDER = (
    "prompted_llm_raw",
    "prompted_llm_validated",
    "neurosymbolic_raw",
    "neurosymbolic_validated",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def read_rows(path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook["Ablation"]
    headers = [str(cell.value or "") for cell in sheet[1]]
    return [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def support_tokens(row: dict[str, Any]) -> tuple[list[tuple[float, str, str]], str]:
    case_text = str(row.get("Natural language input") or "")
    if str(row.get("System") or "").startswith("prompted"):
        return numeric_tokens(case_text) + numeric_tokens(str(row.get("Prompt") or "")), "Case plus complete prompt"
    return numeric_tokens(case_text) + structured_support(str(row.get("Structured result JSON") or "")), "Case plus deterministic structured state"


def result_row(row: dict[str, Any]) -> dict[str, Any]:
    answer = str(row.get("Final output") or "")
    tokens = numeric_tokens(answer)
    support, reference = support_tokens(row)
    traced = [token for token in tokens if is_traceable(token, support)]
    unsupported = [token[2] for token in tokens if not is_traceable(token, support)]
    return {
        "Case ID": row.get("Case ID"),
        "System": row.get("System"),
        "Validator enabled": row.get("Validator enabled"),
        "Status": row.get("Status"),
        "Trace reference": reference,
        "Initial numeric fidelity": row.get("Initial numeric fidelity"),
        "Final numeric fidelity": row.get("Final numeric fidelity"),
        "Retry count": row.get("Retry count"),
        "Output numeric-unit tokens": len(tokens),
        "Traceable numeric-unit tokens": len(traced),
        "Numeric trace rate": len(traced) / len(tokens) if tokens else 1.0,
        "All numeric-unit tokens traceable": not unsupported,
        "Unsupported numeric-unit tokens": "; ".join(unsupported),
        "Initial output": row.get("Initial output"),
        "Final output": answer,
    }


def write_workbook(path: Path, details: list[dict[str, Any]]) -> None:
    workbook = Workbook()
    detail = workbook.active
    detail.title = "Ablation Detail"
    headers = list(details[0])
    detail.append(headers)
    for row in details:
        detail.append([row[key] for key in headers])

    summary = workbook.create_sheet("System Summary")
    summary.append([
        "System", "Outputs", "Numeric tokens", "Traceable tokens", "Pooled numeric trace rate",
        "Outputs with all numeric-unit tokens traceable", "Initial numeric fidelity passes",
        "Final numeric fidelity passes", "Total retries", "Outputs changed by validator",
    ])
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in details:
        if row["Status"] == "completed":
            groups[str(row["System"])].append(row)
    for system in SYSTEM_ORDER:
        group = groups.get(system, [])
        tokens = sum(int(row["Output numeric-unit tokens"]) for row in group)
        traced = sum(int(row["Traceable numeric-unit tokens"]) for row in group)
        summary.append([
            system,
            len(group),
            tokens,
            traced,
            traced / tokens if tokens else "",
            f"{sum(bool(row['All numeric-unit tokens traceable']) for row in group)}/{len(group)}" if group else "",
            f"{sum(bool(row['Initial numeric fidelity']) for row in group)}/{len(group)}" if group else "",
            f"{sum(bool(row['Final numeric fidelity']) for row in group)}/{len(group)}" if group else "",
            sum(int(row["Retry count"] or 0) for row in group),
            sum(str(row["Initial output"] or "") != str(row["Final output"] or "") for row in group),
        ])

    paired = workbook.create_sheet("Paired Validator Effect")
    paired.append([
        "Architecture", "Paired cases", "Raw all-traceable", "Validated all-traceable",
        "Improved cases", "Regressed cases", "Unchanged cases", "Validator retries",
        "Interpretation",
    ])
    by_case = {(str(row["Case ID"]), str(row["System"])): row for row in details if row["Status"] == "completed"}
    for architecture, raw_system, validated_system in (
        ("Rule-prompted LLM", "prompted_llm_raw", "prompted_llm_validated"),
        ("Neuro-symbolic system", "neurosymbolic_raw", "neurosymbolic_validated"),
    ):
        pairs = [
            (by_case[(case_id, raw_system)], by_case[(case_id, validated_system)])
            for case_id in sorted({key[0] for key in by_case})
            if (case_id, raw_system) in by_case and (case_id, validated_system) in by_case
        ]
        raw_pass = sum(bool(raw["All numeric-unit tokens traceable"]) for raw, _ in pairs)
        validated_pass = sum(bool(validated["All numeric-unit tokens traceable"]) for _, validated in pairs)
        improved = sum(not bool(raw["All numeric-unit tokens traceable"]) and bool(validated["All numeric-unit tokens traceable"]) for raw, validated in pairs)
        regressed = sum(bool(raw["All numeric-unit tokens traceable"]) and not bool(validated["All numeric-unit tokens traceable"]) for raw, validated in pairs)
        unchanged = len(pairs) - improved - regressed
        retries = sum(int(validated["Retry count"] or 0) for _, validated in pairs)
        paired.append([
            architecture, len(pairs), f"{raw_pass}/{len(pairs)}" if pairs else "", f"{validated_pass}/{len(pairs)}" if pairs else "",
            improved, regressed, unchanged, retries,
            "Paired raw and validated rows share the same initial output; this estimates the effect of the bounded validator and rewrite policy within the evaluated configuration.",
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
            sheet.column_dimensions[column[0].column_letter].width = min(
                72, max(14, max(len(str(cell.value or "")) for cell in column) + 2)
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def main() -> None:
    args = parse_args()
    details = [result_row(row) for row in read_rows(args.input) if row.get("Case ID")]
    if not details:
        raise ValueError("No ablation rows found.")
    write_workbook(args.output, details)
    print(f"Wrote {len(details)} ablation evaluation rows to {args.output}.")


if __name__ == "__main__":
    main()
