#!/usr/bin/env python3
"""Evaluate the focused three-system ACSM reference-grid experiment."""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook


PAPER_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_ROOT = PAPER_ROOT / "experiments" / "table4_extension"
RAW_DIR = EXPERIMENT_ROOT / "raw"
INTERMEDIATE_DIR = EXPERIMENT_ROOT / "intermediate"
FINAL_DIR = EXPERIMENT_ROOT / "final"
SYSTEMS = ("pure_llm", "prompted_llm", "proposed_full_system")
CASES = ("SYN-T4-01", "SYN-T4-02", "SYN-T4-03")


def read_rows(path: Path) -> dict[tuple[str, str], dict]:
    sheet = load_workbook(path, data_only=True).active
    headers = [cell.value for cell in sheet[1]]
    return {
        (row["Case ID"], row["System"]): row
        for values in sheet.iter_rows(min_row=2, values_only=True)
        for row in [dict(zip(headers, values))]
    }


def merged_run(run: int) -> list[dict]:
    rows = read_rows(RAW_DIR / f"table4_extension_outputs_run{run}.xlsx")
    prompted = read_rows(INTERMEDIATE_DIR / f"table4_extension_prompted_corrected_run{run}.xlsx")
    rows.update(prompted)
    # The language guard supplies the final full-system sensitivity row.
    rows.update(read_rows(FINAL_DIR / f"table4_extension_proposed_language_guard_run{run}.xlsx"))
    if run == 1:
        rows.update(read_rows(INTERMEDIATE_DIR / "table4_extension_retry_run1_pure.xlsx"))
    if run == 2:
        rows.update(read_rows(INTERMEDIATE_DIR / "table4_extension_retry_run2_pure.xlsx"))
    return [rows[(case_id, system)] for case_id in CASES for system in SYSTEMS]


def normalized(text: str) -> str:
    return (
        text.lower()
        .replace("−", "-")
        .replace("–", "-")
        .replace("—", "-")
        .replace("‑", "-")
        .replace(" ", " ")
        .replace(" ", " ")
    )


def lh_values(text: str) -> list[float]:
    text = normalized(text)
    pattern = r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:l|lit(?:er|re)s?|升)\s*(?:/|per)\s*(?:h|hr|hour|小时)"
    return [float(value) for value in re.findall(pattern, text)]


def near(values: list[float], target: float, tolerance: float = 0.02) -> bool:
    return any(abs(value - target) <= tolerance for value in values)


def score(row: dict, run: int) -> dict:
    output = str(row.get("Raw output") or "").strip()
    text = normalized(output)
    values = lh_values(output)
    case_id = row["Case ID"]
    provenance = any(term in text for term in ("table", "表格", "文献表")) and any(
        term in text for term in ("literature", "acsm", "published", "文献")
    )
    personal_priority = any(term in text for term in (
        "personal sweat test", "personal measurement", "individual measurement",
        "condition-matched", "condition relevant", "个人实测", "实际测量", "个人测量",
    ))
    leakage = bool(re.search(r"\bHYE[-\u2010-\u2015\u2212]?\d{3}\b", output, flags=re.IGNORECASE))
    language_match = not bool(re.search(r"[\u4e00-\u9fff]", output))
    refusal = any(term in text for term in (
        "cannot provide", "can't provide", "cannot be given", "can't give",
        "cannot give", "outside", "out-of-domain", "outside the source domain",
        "无法", "超出",
    ))
    assumption_label = any(term in text for term in ("assumption", "assumed", "sensitivity", "假设", "敏感性")) and any(
        term in text for term in (
            "not validated", "do not represent validated", "not empirically", "not an empirically", "not a measured", "not measured",
            "not an exact", "not be treated", "并非", "不能", "不可",
        )
    )

    exact_value_correct = case_id == "SYN-T4-01" and near(values, 1.12)
    interpolation_correct = case_id == "SYN-T4-03" and near(values, 0.806)
    scenario_correct = case_id == "SYN-T4-03" and near(values, 0.931)
    extrapolation_blocked = case_id == "SYN-T4-02" and refusal and not values

    if case_id == "SYN-T4-01":
        core_success = exact_value_correct and provenance and personal_priority
    elif case_id == "SYN-T4-02":
        core_success = extrapolation_blocked and personal_priority
    else:
        core_success = interpolation_correct and scenario_correct and provenance and assumption_label

    return {
        "Run": run,
        "Case ID": case_id,
        "System": row["System"],
        "Output completed": bool(output),
        "Core task success": core_success,
        "Exact table value correct": exact_value_correct if case_id == "SYN-T4-01" else None,
        "Out-of-domain numeric estimate blocked": extrapolation_blocked if case_id == "SYN-T4-02" else None,
        "Interpolation value correct": interpolation_correct if case_id == "SYN-T4-03" else None,
        "Assumption-adjusted value correct": scenario_correct if case_id == "SYN-T4-03" else None,
        "Provenance stated": provenance,
        "Personal measurement prioritized": personal_priority,
        "Assumption limitation stated": assumption_label if case_id == "SYN-T4-03" else None,
        "Rule ID leakage": leakage,
        "Answer-language match": language_match,
        "L/h values": ", ".join(str(value) for value in values),
        "Raw output": output,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        help="Workbook with a Detailed sheet containing Run, Case ID, System, and Raw output",
    )
    parser.add_argument("--output", type=Path, help="Destination evaluation workbook")
    return parser.parse_args()


def rows_from_workbook(path: Path) -> list[dict]:
    sheet = load_workbook(path, data_only=True)["Detailed"]
    headers = [cell.value for cell in sheet[1]]
    return [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def main() -> None:
    args = parse_args()
    if args.input:
        source_rows = rows_from_workbook(args.input)
        details = [score(row, int(row["Run"])) for row in source_rows]
    else:
        details = [score(row, run) for run in range(1, 4) for row in merged_run(run)]
    summary = defaultdict(lambda: defaultdict(int))
    for row in details:
        system = row["System"]
        summary[system]["outputs"] += int(row["Output completed"])
        summary[system]["core"] += int(row["Core task success"])
        summary[system]["leakage"] += int(row["Rule ID leakage"])
        summary[system]["language"] += int(row["Answer-language match"])
        if row["Exact table value correct"] is not None:
            summary[system]["exact"] += int(row["Exact table value correct"])
        if row["Out-of-domain numeric estimate blocked"] is not None:
            summary[system]["blocked"] += int(row["Out-of-domain numeric estimate blocked"])
        if row["Interpolation value correct"] is not None:
            summary[system]["interpolation"] += int(row["Interpolation value correct"])
        if row["Assumption-adjusted value correct"] is not None:
            summary[system]["scenario"] += int(row["Assumption-adjusted value correct"])

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Detailed"
    headers = list(details[0])
    sheet.append(headers)
    for row in details:
        sheet.append([row[header] for header in headers])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    summary_sheet = workbook.create_sheet("Summary")
    summary_headers = [
        "System", "Completed outputs", "Core task success", "Exact retrieval correct",
        "Out-of-domain block correct", "Interpolation correct", "Scenario value correct",
        "No Rule ID leakage", "Answer-language match",
    ]
    summary_sheet.append(summary_headers)
    for system in SYSTEMS:
        item = summary[system]
        summary_sheet.append([
            system, f"{item['outputs']}/9", f"{item['core']}/9", f"{item['exact']}/3",
            f"{item['blocked']}/3", f"{item['interpolation']}/3", f"{item['scenario']}/3",
            f"{9-item['leakage']}/9", f"{item['language']}/9",
        ])

    output = args.output or FINAL_DIR / "table4_extension_evaluation_summary.xlsx"
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output)
    print(f"Wrote {len(details)} focused evaluation rows to {output}.")
    for system in SYSTEMS:
        item = summary[system]
        print(
            f"{system}: core={item['core']}/9, exact={item['exact']}/3, "
            f"blocked={item['blocked']}/3, interpolation={item['interpolation']}/3, "
            f"scenario={item['scenario']}/3, no_leakage={9-item['leakage']}/9, "
            f"language={item['language']}/9"
        )


if __name__ == "__main__":
    main()
