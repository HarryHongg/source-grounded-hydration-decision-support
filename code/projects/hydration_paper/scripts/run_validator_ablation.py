#!/usr/bin/env python3
"""Run a paired validator ablation on the current 18-case hydration comparison set.

For each architecture, the raw and validator-enabled conditions share one initial
generation. The validator-enabled condition preserves that answer when it passes
the language and numeric-fidelity checks and otherwise permits at most two
output-only rewrites. This makes the validator effect paired within each case.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PAPER_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PAPER_ROOT.parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from projects.general_nutrition_agent.engine import inference_agent as engine
from projects.hydration_paper.scripts.evaluate_current_trace_fidelity import (
    is_traceable,
    numeric_tokens,
    structured_support,
)
from projects.hydration_paper.scripts.run_hydration_comparison import (
    BASE_PROMPT,
    HYDRATION_RULES,
    RULE_PROMPT,
    VERBALIZER_PROMPT,
    api_client,
    call_llm,
    detect_case_language,
    language_matches,
    load_cases,
    load_config,
    parser_prompt,
)


DEFAULT_CASES = PAPER_ROOT / "case_sets" / "current_35_rule_architecture_comparison_cases.xlsx"
DEFAULT_OUTPUT = PAPER_ROOT / "experiments" / "validator_ablation" / "validator_ablation_outputs.xlsx"

SYSTEMS = (
    "prompted_llm_raw",
    "prompted_llm_validated",
    "neurosymbolic_raw",
    "neurosymbolic_validated",
)

PROMPTED_OUTPUT_CONTRACT = """

OUTPUT CONTRACT: Answer in {required_language}. Use only facts in the Case and
the supplied Rules. Copy a number with a unit only when the same value and a
compatible unit appear in the Case or Rules. Do not create a new value through
subtraction, multiplication, division, rounding, unit conversion, range
construction, or threshold insertion. Do not disclose internal rule IDs.
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "projects/general_nutrition_agent/engine/config.json",
    )
    parser.add_argument("--run", action="store_true", help="Call the configured LLM API.")
    parser.add_argument("--resume", action="store_true", help="Preserve completed paired rows.")
    parser.add_argument("--limit", type=int, help="Restrict the number of cases for a dry run.")
    parser.add_argument("--sleep", type=float, default=0.0)
    parser.add_argument("--max-consecutive-errors", type=int, default=3)
    return parser.parse_args()


def numeric_fidelity_with_support(answer: str, support_text: str) -> tuple[bool, list[str]]:
    support = numeric_tokens(support_text)
    unsupported = [token[2] for token in numeric_tokens(answer) if not is_traceable(token, support)]
    return not unsupported, unsupported


def validate_and_retry(
    client: Any,
    config: dict[str, Any],
    initial_answer: str,
    prompt: str,
    required_language: str,
    support_text: str,
    max_retries: int = 2,
) -> tuple[str, bool, bool, int, bool, bool]:
    """Return an accepted output or the final bounded rewrite attempt."""
    initial_language = language_matches(initial_answer, required_language)
    initial_numeric, unsupported = numeric_fidelity_with_support(initial_answer, support_text)
    answer = initial_answer
    final_language = initial_language
    final_numeric = initial_numeric
    retries = 0
    while (not final_language or not final_numeric) and retries < max_retries:
        retries += 1
        reasons = []
        if not final_language:
            reasons.append(f"the response language was not {required_language}")
        if not final_numeric:
            reasons.append("these numeric-unit tokens were absent from the permitted support: " + ", ".join(unsupported))
        retry_prompt = prompt + f"""

OUTPUT VALIDATION FAILED: {'; '.join(reasons)}.
Rewrite the complete answer in {required_language}. Remove unsupported numeric-unit tokens.
Preserve only supported facts. Do not mention validation or a previous answer.
"""
        answer = call_llm(client, config, retry_prompt, 0.0)
        final_language = language_matches(answer, required_language)
        final_numeric, unsupported = numeric_fidelity_with_support(answer, support_text)
    return answer, initial_language, initial_numeric, retries, final_language, final_numeric


def load_existing(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    if not path.exists():
        return {}
    workbook = load_workbook(path, data_only=True)
    if "Ablation" not in workbook.sheetnames:
        return {}
    sheet = workbook["Ablation"]
    headers = [str(cell.value or "") for cell in sheet[1]]
    return {
        (str(row.get("Case ID")), str(row.get("System"))): row
        for values in sheet.iter_rows(min_row=2, values_only=True)
        for row in [dict(zip(headers, values))]
        if row.get("Case ID") and row.get("System")
    }


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Ablation"
    headers = [
        "Case ID", "System", "Validator enabled", "Status", "Natural language input",
        "Prompt", "Parser JSON", "Structured result JSON", "Activated rule IDs",
        "Initial output", "Final output", "Error", "Detected case language",
        "Initial language match", "Initial numeric fidelity", "Retry count",
        "Final language match", "Final numeric fidelity", "Validation support",
    ]
    sheet.append(headers)
    for row in rows:
        sheet.append([row.get(header, "") for header in headers])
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
            75, max(14, max(len(str(cell.value or "")) for cell in column) + 2)
        )
    workbook.save(path)


def make_row(case_id: str, system: str, case_text: str) -> dict[str, Any]:
    return {
        "Case ID": case_id,
        "System": system,
        "Validator enabled": system.endswith("validated"),
        "Status": "prepared",
        "Natural language input": case_text,
        "Prompt": "",
        "Parser JSON": "",
        "Structured result JSON": "",
        "Activated rule IDs": "",
        "Initial output": "",
        "Final output": "",
        "Error": "",
        "Detected case language": "",
        "Initial language match": "",
        "Initial numeric fidelity": "",
        "Retry count": "",
        "Final language match": "",
        "Final numeric fidelity": "",
        "Validation support": "",
    }


def completed(row: dict[str, Any] | None) -> bool:
    return bool(row and row.get("Status") == "completed" and str(row.get("Final output") or "").strip())


def store_pair(
    rows: dict[tuple[str, str], dict[str, Any]],
    case_id: str,
    raw_system: str,
    validated_system: str,
    case_text: str,
    prompt: str,
    initial_answer: str,
    required_language: str,
    support_text: str,
    parser_json: str = "",
    structured_json: str = "",
    activated_rule_ids: str = "",
    client: Any = None,
    config: dict[str, Any] | None = None,
) -> None:
    raw_key = (case_id, raw_system)
    validated_key = (case_id, validated_system)
    existing_validated = rows.get(validated_key)
    if completed(existing_validated):
        recorded_initial = str(existing_validated.get("Initial output") or "")
        if recorded_initial != initial_answer:
            raise ValueError(
                f"Resume pairing mismatch for {case_id} {validated_system}: "
                "the stored validator-enabled output belongs to a different initial answer. "
                "Use a new output path to create a fresh paired run."
            )
    raw_row = rows.get(raw_key, make_row(case_id, raw_system, case_text))
    raw_row.update({
        "Status": "completed",
        "Prompt": prompt,
        "Parser JSON": parser_json,
        "Structured result JSON": structured_json,
        "Activated rule IDs": activated_rule_ids,
        "Initial output": initial_answer,
        "Final output": initial_answer,
        "Detected case language": required_language,
        "Initial language match": language_matches(initial_answer, required_language),
        "Initial numeric fidelity": numeric_fidelity_with_support(initial_answer, support_text)[0],
        "Retry count": 0,
        "Final language match": language_matches(initial_answer, required_language),
        "Final numeric fidelity": numeric_fidelity_with_support(initial_answer, support_text)[0],
        "Validation support": "Case plus complete prompt" if raw_system.startswith("prompted") else "Case plus deterministic structured state",
    })
    rows[raw_key] = raw_row

    if completed(existing_validated):
        return
    if client is None or config is None:
        validated_row = rows.get(validated_key, make_row(case_id, validated_system, case_text))
        validated_row.update({
            "Prompt": prompt,
            "Parser JSON": parser_json,
            "Structured result JSON": structured_json,
            "Activated rule IDs": activated_rule_ids,
            "Initial output": initial_answer,
            "Detected case language": required_language,
            "Validation support": raw_row["Validation support"],
        })
        rows[validated_key] = validated_row
        return

    final_answer, initial_language, initial_numeric, retries, final_language, final_numeric = validate_and_retry(
        client, config, initial_answer, prompt, required_language, support_text
    )
    validated_row = rows.get(validated_key, make_row(case_id, validated_system, case_text))
    validated_row.update({
        "Status": "completed",
        "Prompt": prompt,
        "Parser JSON": parser_json,
        "Structured result JSON": structured_json,
        "Activated rule IDs": activated_rule_ids,
        "Initial output": initial_answer,
        "Final output": final_answer,
        "Detected case language": required_language,
        "Initial language match": initial_language,
        "Initial numeric fidelity": initial_numeric,
        "Retry count": retries,
        "Final language match": final_language,
        "Final numeric fidelity": final_numeric,
        "Validation support": raw_row["Validation support"],
    })
    rows[validated_key] = validated_row


def main() -> None:
    args = parse_args()
    cases = load_cases(args.cases)
    if args.limit:
        cases = cases[: args.limit]
    config = load_config(args.config)
    client = api_client(config) if args.run else None
    rules_text = (PAPER_ROOT / "knowledge_base" / "hydration_electrolyte_rules.md").read_text(encoding="utf-8")
    rows = load_existing(args.output) if args.resume else {}
    consecutive_errors = 0

    for index, case in enumerate(cases, start=1):
        case_id = case["Case ID"]
        case_text = case["Natural language input"]
        required_language = detect_case_language(case_text)
        print(f"[{index}/{len(cases)}] preparing {case_id}", flush=True)
        try:
            prompted_raw_key = (case_id, "prompted_llm_raw")
            prompted_validated_key = (case_id, "prompted_llm_validated")
            prompted_prompt = RULE_PROMPT.format(
                base_prompt=BASE_PROMPT.format(case_text=case_text), rules_text=rules_text
            ) + PROMPTED_OUTPUT_CONTRACT.format(required_language=required_language)
            prompted_initial = str(rows.get(prompted_raw_key, {}).get("Initial output") or "")
            if not prompted_initial and args.run:
                print(f"[{index}/{len(cases)}] running prompted initial", flush=True)
                prompted_initial = call_llm(client, config, prompted_prompt, 0.1)
            if prompted_initial:
                store_pair(
                    rows, case_id, "prompted_llm_raw", "prompted_llm_validated", case_text,
                    prompted_prompt, prompted_initial, required_language,
                    case_text + "\n" + prompted_prompt, client=client, config=config,
                )
            else:
                for system in ("prompted_llm_raw", "prompted_llm_validated"):
                    row = rows.get((case_id, system), make_row(case_id, system, case_text))
                    row.update({"Prompt": prompted_prompt, "Detected case language": required_language, "Validation support": "Case plus complete prompt"})
                    rows[(case_id, system)] = row

            ns_raw_key = (case_id, "neurosymbolic_raw")
            ns_initial = str(rows.get(ns_raw_key, {}).get("Initial output") or "")
            parser_json = str(rows.get(ns_raw_key, {}).get("Parser JSON") or "")
            structured_json = str(rows.get(ns_raw_key, {}).get("Structured result JSON") or "")
            activated_rule_ids = str(rows.get(ns_raw_key, {}).get("Activated rule IDs") or "")
            if not structured_json and args.run:
                print(f"[{index}/{len(cases)}] running extraction", flush=True)
                parser_json = call_llm(client, config, parser_prompt(case_text), 0.0)
                parsed = engine._loads_json_object(parser_json)
                structured = engine.infer_structured(case_text, parsed, rules_override=HYDRATION_RULES)
                structured_json = json.dumps(structured, ensure_ascii=False)
                activated_rule_ids = ",".join(structured["activated_rule_ids"])
            ns_prompt = ""
            if structured_json:
                ns_prompt = VERBALIZER_PROMPT.format(
                    case_text=case_text,
                    result_json=structured_json,
                    required_language=required_language,
                )
            if not ns_initial and args.run and ns_prompt:
                print(f"[{index}/{len(cases)}] running neuro-symbolic initial", flush=True)
                ns_initial = call_llm(client, config, ns_prompt, 0.1)
            if ns_initial:
                store_pair(
                    rows, case_id, "neurosymbolic_raw", "neurosymbolic_validated", case_text,
                    ns_prompt, ns_initial, required_language,
                    case_text + "\n" + structured_json, parser_json, structured_json,
                    activated_rule_ids, client, config,
                )
            else:
                for system in ("neurosymbolic_raw", "neurosymbolic_validated"):
                    row = rows.get((case_id, system), make_row(case_id, system, case_text))
                    row.update({
                        "Prompt": ns_prompt,
                        "Parser JSON": parser_json,
                        "Structured result JSON": structured_json,
                        "Activated rule IDs": activated_rule_ids,
                        "Detected case language": required_language,
                        "Validation support": "Case plus deterministic structured state",
                    })
                    rows[(case_id, system)] = row
            consecutive_errors = 0
        except Exception as exc:
            consecutive_errors += 1
            print(f"[{index}/{len(cases)}] error {case_id}: {type(exc).__name__}: {exc}", flush=True)
            for system in SYSTEMS:
                key = (case_id, system)
                if not completed(rows.get(key)):
                    row = rows.get(key, make_row(case_id, system, case_text))
                    row.update({"Status": "error", "Error": f"{type(exc).__name__}: {exc}"})
                    rows[key] = row
        write_rows(args.output, [rows[key] for key in sorted(rows)])
        if args.max_consecutive_errors and consecutive_errors >= args.max_consecutive_errors:
            raise RuntimeError(f"Stopped after {consecutive_errors} consecutive case errors. Completed pairs remain resumable.")
        if args.run and args.sleep:
            time.sleep(args.sleep)

    write_rows(args.output, [rows[key] for key in sorted(rows)])
    print(f"Wrote {len(rows)} ablation rows to {args.output} ({'API run' if args.run else 'prompt dry-run'}).")


if __name__ == "__main__":
    main()
