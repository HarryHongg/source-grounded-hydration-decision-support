#!/usr/bin/env python3
"""Compare gold-state and parsed-state propagation through the hydration system."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PAPER_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PAPER_ROOT.parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from projects.general_nutrition_agent.engine import inference_agent as engine
from projects.hydration_paper.scripts.run_hydration_comparison import (
    VERBALIZER_PROMPT,
    api_client,
    call_llm,
    detect_case_language,
    load_config,
    numeric_fidelity,
)

RULES = json.loads((PAPER_ROOT / "knowledge_base" / "hydration_runtime_rule_index.json").read_text(encoding="utf-8"))
DEFAULT_INPUT = PAPER_ROOT / "experiments" / "parser_benchmark" / "parser_benchmark_outputs.xlsx"
DEFAULT_OUTPUT = PAPER_ROOT / "experiments" / "parser_benchmark" / "parser_error_propagation_deterministic.xlsx"
DEFAULT_PAIRED_OUTPUT = PAPER_ROOT / "experiments" / "parser_benchmark" / "parser_error_propagation_paired_answers.xlsx"


def rows(path: Path, sheet_name: str) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook[sheet_name]
    headers = [str(cell.value or "") for cell in sheet[1]]
    return [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def state_value(item: Any) -> Any:
    return item.get("value") if isinstance(item, dict) and "value" in item else item


def changed_state_keys(gold: dict, parsed: dict) -> list[str]:
    left, right = gold.get("state", {}), parsed.get("state", {})
    return sorted(k for k in set(left) | set(right) if state_value(left.get(k)) != state_value(right.get(k)))


def effects(result: dict) -> dict[str, str]:
    return {str(item.get("rule_id")): str(item.get("effect") or "INFO") for item in result.get("rule_outputs", [])}


def style(workbook: Workbook) -> None:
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
            sheet.column_dimensions[column[0].column_letter].width = min(70, max(14, max(len(str(c.value or "")) for c in column) + 2))


def verbalize(client, config: dict, case_text: str, structured: dict) -> tuple[str, bool]:
    structured_json = json.dumps(structured, ensure_ascii=False)
    language = detect_case_language(case_text)
    prompt = VERBALIZER_PROMPT.format(case_text=case_text, result_json=structured_json, required_language=language)
    answer = call_llm(client, config, prompt, 0.0)
    fidelity, unsupported = numeric_fidelity(answer, case_text, structured_json)
    if not fidelity:
        prompt += "\n\nRemove these unsupported numeric-unit tokens and rewrite the complete answer: " + ", ".join(unsupported)
        answer = call_llm(client, config, prompt, 0.0)
        fidelity, _ = numeric_fidelity(answer, case_text, structured_json)
    return answer, fidelity


def build_audit(input_path: Path) -> list[dict[str, Any]]:
    source = [row for row in rows(input_path, "Parser Outputs") if row.get("Status") == "completed"]
    output = []
    for row in source:
        gold_vars = json.loads(row["Gold variables JSON"])
        parsed_vars = json.loads(row["Parsed variables JSON"])
        case_text = str(row["Natural language input"])
        gold_result = engine.infer_structured(case_text, gold_vars, rules_override=RULES)
        parsed_result = engine.infer_structured(case_text, parsed_vars, rules_override=RULES)
        gold_rules = set(gold_result.get("activated_rule_ids", []))
        parsed_rules = set(parsed_result.get("activated_rule_ids", []))
        missed, extra = sorted(gold_rules-parsed_rules), sorted(parsed_rules-gold_rules)
        changed = changed_state_keys(gold_result, parsed_result)
        effect_map = {**effects(gold_result), **effects(parsed_result)}
        safeguard_rule_difference = any(effect_map.get(rule) in {"WARN", "BLOCK"} for rule in missed + extra)
        if safeguard_rule_difference:
            propagation_class = "safeguard_related_rule_difference"
        elif missed or extra:
            propagation_class = "functional_rule_difference"
        elif changed:
            propagation_class = "state_difference_without_rule_change"
        else:
            propagation_class = "no_downstream_difference"
        output.append({
            "Case ID": row["Case ID"], "Category": row["Category"], "Natural language input": case_text,
            "Author-reference rule IDs": ",".join(sorted(gold_rules)), "Parsed-state rule IDs": ",".join(sorted(parsed_rules)),
            "Missed rule IDs": ",".join(missed), "Extra rule IDs": ",".join(extra),
            "Rule activation exact match": gold_rules == parsed_rules,
            "Changed state keys": ",".join(changed), "Propagation class": propagation_class,
            "Author-reference safeguard effects": ",".join(sorted(k for k,v in effects(gold_result).items() if v in {"WARN","BLOCK"})),
            "Parsed-state safeguard effects": ",".join(sorted(k for k,v in effects(parsed_result).items() if v in {"WARN","BLOCK"})),
            "Author-reference structured JSON": json.dumps(gold_result, ensure_ascii=False),
            "Parsed-state structured JSON": json.dumps(parsed_result, ensure_ascii=False),
        })
    return output


def write_audit(output: list[dict[str, Any]], output_path: Path) -> None:
    workbook = Workbook(); detail = workbook.active; detail.title = "Propagation Audit"
    headers = list(output[0]); detail.append(headers)
    for item in output: detail.append([item[h] for h in headers])
    summary = workbook.create_sheet("Summary"); summary.append(["Metric","Count","Denominator"])
    n=len(output)
    summary_rows = [
        ("Completed parser cases",n,n),
        ("Exact rule-activation matches",sum(x["Rule activation exact match"] for x in output),n),
        ("Cases with any rule difference",sum(not x["Rule activation exact match"] for x in output),n),
        ("Cases with safeguard-related rule difference",sum(x["Propagation class"]=="safeguard_related_rule_difference" for x in output),n),
        ("Cases with functional non-safeguard rule difference",sum(x["Propagation class"]=="functional_rule_difference" for x in output),n),
        ("Cases with state difference but no rule change",sum(x["Propagation class"]=="state_difference_without_rule_change" for x in output),n),
        ("Cases with no downstream difference",sum(x["Propagation class"]=="no_downstream_difference" for x in output),n),
    ]
    for item in summary_rows: summary.append(item)
    style(workbook); output_path.parent.mkdir(parents=True, exist_ok=True); workbook.save(output_path)
    print(f"Wrote {n} propagation rows to {output_path}.")


def write_paired_answers(audit: list[dict[str, Any]], paired_path: Path, config_path: Path) -> None:
    selected = [row for row in audit if not row["Rule activation exact match"]]
    client = api_client(load_config(config_path))
    config = load_config(config_path)
    paired = []
    for index, row in enumerate(selected, 1):
        case_text = row["Natural language input"]
        reference_result = json.loads(row["Author-reference structured JSON"])
        parsed_result = json.loads(row["Parsed-state structured JSON"])
        print(f"[{index}/{len(selected)}] paired verbalization {row['Case ID']}", flush=True)
        reference_answer, reference_numeric = verbalize(client, config, case_text, reference_result)
        parsed_answer, parsed_numeric = verbalize(client, config, case_text, parsed_result)
        paired.append({
            "Case ID": row["Case ID"], "Propagation class": row["Propagation class"],
            "Missed rule IDs": row["Missed rule IDs"], "Extra rule IDs": row["Extra rule IDs"],
            "Natural language input": case_text,
            "Author-reference structured JSON": row["Author-reference structured JSON"],
            "Parsed-state structured JSON": row["Parsed-state structured JSON"],
            "Author-reference answer": reference_answer, "Parsed-state answer": parsed_answer,
            "Author-reference answer numeric fidelity": reference_numeric,
            "Parsed-state answer numeric fidelity": parsed_numeric,
        })
    workbook = Workbook(); sheet = workbook.active; sheet.title = "Paired Answers"
    headers = list(paired[0]) if paired else ["Case ID"]
    sheet.append(headers)
    for item in paired: sheet.append([item[h] for h in headers])
    style(workbook); paired_path.parent.mkdir(parents=True, exist_ok=True); workbook.save(paired_path)
    print(f"Wrote {len(paired)} paired-answer rows to {paired_path}.")


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=DEFAULT_INPUT)
    parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT)
    parser.add_argument("--paired-output",type=Path,default=DEFAULT_PAIRED_OUTPUT)
    parser.add_argument("--config",type=Path,default=PROJECT_ROOT / "projects/general_nutrition_agent/engine/config.json")
    parser.add_argument("--run-verbalizer",action="store_true")
    args=parser.parse_args()
    audit = build_audit(args.input)
    write_audit(audit, args.output)
    if args.run_verbalizer:
        write_paired_answers(audit, args.paired_output, args.config)


if __name__ == "__main__":
    main()
