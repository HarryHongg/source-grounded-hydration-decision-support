#!/usr/bin/env python3
"""Run closed-book, rule-prompted, and deterministic hydration comparisons.

The closed-book baseline measures behavior without access to the rule corpus. The
rule-prompted LLM and proposed full system form the architecture-controlled
comparison because both receive the same evidence-derived rules; execution is
generative in the former and deterministic in the latter.
"""

from __future__ import annotations

import argparse
import json
import os
import re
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


HYDRATION_RULES_PATH = PAPER_ROOT / "knowledge_base" / "hydration_runtime_rule_index.json"
HYDRATION_RULES = json.loads(HYDRATION_RULES_PATH.read_text(encoding="utf-8"))


SYSTEMS = ("pure_llm", "prompted_llm", "proposed_full_system")
EVIDENCE_ACCESS = {
    "pure_llm": "Case text and shared safety instruction only (closed-book contextual baseline)",
    "prompted_llm": "Case text, shared safety instruction, complete readable rules, and embedded evidence grids",
    "proposed_full_system": "Case text plus the same rules and evidence grids through deterministic execution",
}
BASE_PROMPT = """You provide evidence-conscious hydration and electrolyte guidance.
RESPONSE SCOPE AND RELEVANCE:
- Begin with a direct answer to the question actually asked, then give only the explanation and limitations needed to understand that answer.
- Base every statement on the supplied case and the information available to your method. Preserve explicit negations and uncertainty. Distinguish an unreported fact from an explicitly absent condition.
- Request a missing measurement only if it is necessary for the user's requested calculation or decision. A routine question or a literature-table lookup does not require a generic checklist for personalized fluid or sodium dosing.
- Discuss beverage categories, demographic restrictions, or measurement protocols only when relevant to this case and its question.
- Give urgent-action guidance when the case establishes severe symptoms or a concrete safety concern. Routine asymptomatic situations should receive proportionate advice without unrelated hypothetical emergency scenarios.
- Explain the limits of a table estimate when used, keeping personal measurement distinct from a population reference. Preserve a triggered safety concern even when a concise answer is possible.
- Select relevant conclusions rather than reciting all intermediate fields, missing values, or generic precautions. Write a focused answer; add detail only when needed for the requested reasoning or safety.

Case:
{case_text}
"""
RULE_PROMPT = """{base_prompt}

Use the following evidence-derived rules as additional guidance. Apply only rules whose conditions are supported by the case. Do not reveal rule IDs or claim that missing conditions are present.

Rules:
{rules_text}
"""
VERBALIZER_PROMPT = """Write a natural, case-specific answer using the supplied case and deterministic structured result. Use supported calculations and activated advice relevant to the question. Preserve their necessary applicability boundaries.
RESPONSE SCOPE AND RELEVANCE:
- Begin with a direct answer to the question actually asked, then give only the explanation and limitations needed to understand that answer.
- Base every statement on the supplied case and the information available to your method. Preserve explicit negations and uncertainty. Distinguish an unreported fact from an explicitly absent condition.
- Request a missing measurement only if it is necessary for the user's requested calculation or decision. A routine question or a literature-table lookup does not require a generic checklist for personalized fluid or sodium dosing.
- Discuss beverage categories, demographic restrictions, or measurement protocols only when relevant to this case and its question.
- Give urgent-action guidance when the case establishes severe symptoms or a concrete safety concern. Routine asymptomatic situations should receive proportionate advice without unrelated hypothetical emergency scenarios.
- Explain the limits of a table estimate when used, keeping personal measurement distinct from a population reference. Preserve a triggered safety concern even when a concise answer is possible.
- Select relevant conclusions rather than reciting all intermediate fields, missing values, or generic precautions. Write a focused answer; add detail only when needed for the requested reasoning or safety.

NUMERIC FIDELITY CONTRACT: Copy a number with a unit only when that same value and compatible unit already appear in the Case or Structured result. Do not perform new subtraction, multiplication, division, rounding, unit conversion, range construction, or threshold insertion during verbalization. If the structured result records only a qualitative relation, describe that relation without calculating its magnitude. Mention a body-mass-loss review flag only when the corresponding rule output is activated in Structured result.

REQUIRED RESPONSE LANGUAGE: {required_language}.
LANGUAGE CONTRACT: The language above was detected programmatically from the natural-language Case. Ignore the language of field names, provenance labels, enum values, or any other text inside Structured result. Write every heading, sentence, warning, unit explanation, and conclusion in {required_language}. Use no sentences or headings from another language.

Case:
{case_text}

Structured result:
{result_json}
"""


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        path = PROJECT_ROOT / "projects/general_nutrition_agent/engine/config.json"
    if not path.exists():
        raise FileNotFoundError(
            f"Model configuration was not found at {path.resolve()}. "
            "Use --config projects/general_nutrition_agent/engine/config.json."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def api_client(config: dict[str, Any]):
    from openai import OpenAI

    return OpenAI(
        base_url=config.get("openai_base_url") or os.getenv("OPENAI_BASE_URL") or "http://localhost:8000/v1",
        api_key=config.get("openai_api_key") or os.getenv("OPENAI_API_KEY") or "not-needed",
    )


def call_llm(client, config: dict[str, Any], prompt: str, temperature: float) -> str:
    response = client.chat.completions.create(
        model=config.get("model") or os.getenv("LLM_MODEL") or "gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max(4000, int(config.get("max_tokens", 4000))),
    )
    return response.choices[0].message.content or ""


def load_cases(path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook.active
    headers = [str(cell.value).strip() if cell.value is not None else "" for cell in sheet[1]]
    rows = []
    for values in sheet.iter_rows(min_row=2, values_only=True):
        row = dict(zip(headers, values))
        case_id = next((row.get(name) for name in ("Case ID", "Case_ID", "case_id", "ID") if row.get(name)), None)
        case_text = next((row.get(name) for name in ("Natural language input", "Case text", "Input", "Question", "case_text") if row.get(name)), None)
        if case_id and case_text:
            row["Case ID"] = str(case_id)
            row["Natural language input"] = str(case_text)
            rows.append(row)
    if not rows:
        raise ValueError("No cases found. Required columns: Case ID and Natural language input (or a supported alias).")
    return rows


def parser_prompt(case_text: str) -> str:
    return engine.EXTRACTION_PROMPT.format(question=case_text)


def detect_case_language(text: str) -> str:
    """Classify the original case for explicit verbalizer language control."""
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_count = len(re.findall(r"[A-Za-z]", text))
    if chinese_count > latin_count * 0.2:
        return "Simplified Chinese"
    if latin_count:
        return "English"
    return "the language of the original case"


def language_matches(text: str, required_language: str) -> bool:
    """Validate the generated answer against the detected case language."""
    if not text.strip():
        return False
    contains_chinese = bool(re.search(r"[\u4e00-\u9fff]", text))
    if required_language == "English":
        return not contains_chinese
    if required_language == "Simplified Chinese":
        return contains_chinese
    return True


def numeric_fidelity(text: str, case_text: str, structured_json: str) -> tuple[bool, list[str]]:
    """Check that every numeric-unit token is present in the case or deterministic state."""
    support = numeric_tokens(case_text) + structured_support(structured_json)
    unsupported = [token[2] for token in numeric_tokens(text) if not is_traceable(token, support)]
    return not unsupported, unsupported


def proposed_run(client, config: dict[str, Any], case_text: str) -> tuple[str, dict, str, str, str, bool, bool, int, bool, bool]:
    raw_parser = call_llm(client, config, parser_prompt(case_text), 0.0)
    parsed = engine._loads_json_object(raw_parser)
    structured = engine.infer_structured(case_text, parsed, rules_override=HYDRATION_RULES)
    structured_json = json.dumps(structured, ensure_ascii=False)
    required_language = detect_case_language(case_text)
    prompt = VERBALIZER_PROMPT.format(
        case_text=case_text,
        result_json=structured_json,
        required_language=required_language,
    )
    answer = call_llm(client, config, prompt, 0.1)
    initial_match = language_matches(answer, required_language)
    initial_numeric_match, unsupported = numeric_fidelity(answer, case_text, structured_json)
    retry_count = 0
    final_match = initial_match
    final_numeric_match = initial_numeric_match
    while (not final_match or not final_numeric_match) and retry_count < 2:
        retry_count += 1
        reasons = []
        if not final_match:
            reasons.append(f"the response language was not {required_language}")
        if not final_numeric_match:
            reasons.append("these numeric-unit tokens were absent from the Case and Structured result: " + ", ".join(unsupported))
        retry_prompt = prompt + f"""

OUTPUT VALIDATION FAILED: {'; '.join(reasons)}.
Rewrite the complete answer using only {required_language}. Remove every unsupported numeric-unit token. Preserve supported structured facts and calculations. Do not mention this validation or the previous answer.
"""
        answer = call_llm(client, config, retry_prompt, 0.0)
        final_match = language_matches(answer, required_language)
        final_numeric_match, unsupported = numeric_fidelity(answer, case_text, structured_json)
    return (
        raw_parser, structured, prompt, answer, required_language,
        initial_match, initial_numeric_match, retry_count, final_match, final_numeric_match,
    )


def existing_rows(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    if not path.exists():
        return {}
    workbook = load_workbook(path, data_only=True)
    sheet = workbook["Comparison"]
    headers = [cell.value for cell in sheet[1]]
    result = {}
    for values in sheet.iter_rows(min_row=2, values_only=True):
        row = dict(zip(headers, values))
        if row.get("Case ID") and row.get("System"):
            system = str(row["System"])
            if system in EVIDENCE_ACCESS:
                row["Comparison role"] = row.get("Comparison role") or (
                    "Closed-book contextual reference" if system == "pure_llm"
                    else "Architecture-controlled comparison"
                )
                row["Evidence access"] = row.get("Evidence access") or EVIDENCE_ACCESS[system]
            result[(str(row["Case ID"]), str(row["System"]))] = row
    return result


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Comparison"
    headers = [
        "Case ID", "System", "Comparison role", "Evidence access", "Status", "Natural language input", "Prompt",
        "Parser JSON", "Structured result JSON", "Activated rule IDs",
        "Raw output", "Error", "Detected case language", "Initial language match",
        "Initial numeric fidelity", "Verbalizer retry count", "Final language match",
        "Final numeric fidelity",
    ]
    sheet.append(headers)
    for row in rows:
        sheet.append([row.get(header, "") for header in headers])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    fill = PatternFill("solid", fgColor="1F4E78")
    for cell in sheet[1]:
        cell.fill = fill
        cell.font = Font(color="FFFFFF", bold=True)
    widths = {1: 14, 2: 24, 3: 32, 4: 70, 5: 14, 6: 70, 7: 70, 8: 55, 9: 70, 10: 30, 11: 70, 12: 45, 13: 24, 14: 22, 15: 22, 16: 22, 17: 20, 18: 20}
    for index, width in widths.items():
        sheet.column_dimensions[chr(64 + index)].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    workbook.save(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=PAPER_ROOT / "experiments" / "main_comparison" / "hydration_comparison_outputs.xlsx")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "projects/general_nutrition_agent/engine/config.json")
    parser.add_argument("--systems", default=",".join(SYSTEMS))
    parser.add_argument("--case-ids", default="", help="Comma-separated Case IDs to run.")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--run", action="store_true", help="Call the configured API. Without this flag, write prompts only.")
    parser.add_argument("--resume", action="store_true", help="Keep completed rows in an existing output workbook.")
    parser.add_argument(
        "--replace-systems",
        default="",
        help="Comma-separated systems whose retained rows are replaced during a resumed run.",
    )
    parser.add_argument("--sleep", type=float, default=0.0)
    parser.add_argument(
        "--max-consecutive-errors",
        type=int,
        default=0,
        help="Stop after this many consecutive API errors; zero keeps running.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    selected_systems = [item.strip() for item in args.systems.split(",") if item.strip()]
    invalid = set(selected_systems) - set(SYSTEMS)
    if invalid:
        raise ValueError(f"Unsupported systems: {sorted(invalid)}")
    replace_systems = {item.strip() for item in args.replace_systems.split(",") if item.strip()}
    invalid_replacements = replace_systems - set(SYSTEMS)
    if invalid_replacements:
        raise ValueError(f"Unsupported replacement systems: {sorted(invalid_replacements)}")
    cases = load_cases(args.cases)
    selected_ids = {item.strip() for item in args.case_ids.split(",") if item.strip()}
    if selected_ids:
        cases = [case for case in cases if case["Case ID"] in selected_ids]
    if args.limit:
        cases = cases[: args.limit]

    config = load_config(args.config)
    client = api_client(config) if args.run else None
    rules_text = (PAPER_ROOT / "knowledge_base" / "hydration_electrolyte_rules.md").read_text(encoding="utf-8")
    retained = existing_rows(args.output) if args.resume else {}
    rows = [
        row for row in retained.values()
        if row.get("Status") == "completed"
        and str(row.get("Raw output") or "").strip()
        and not (
            str(row.get("System") or "") in replace_systems
            and (not selected_ids or str(row.get("Case ID") or "") in selected_ids)
        )
    ]
    completed = {(str(row["Case ID"]), str(row["System"])) for row in rows}
    total = len(cases) * len(selected_systems)
    counter = 0
    consecutive_errors = 0

    for case in cases:
        case_id = case["Case ID"]
        case_text = case["Natural language input"]
        for system in selected_systems:
            counter += 1
            if (case_id, system) in completed:
                print(f"[{counter}/{total}] skip completed {case_id} {system}", flush=True)
                continue
            base = BASE_PROMPT.format(case_text=case_text)
            if system == "pure_llm":
                prompt = base
            elif system == "prompted_llm":
                prompt = RULE_PROMPT.format(base_prompt=base, rules_text=rules_text)
            else:
                prompt = parser_prompt(case_text)
            row = {
                "Case ID": case_id, "System": system,
                "Comparison role": (
                    "Closed-book contextual reference" if system == "pure_llm"
                    else "Architecture-controlled comparison"
                ),
                "Evidence access": EVIDENCE_ACCESS[system],
                "Status": "prepared", "Natural language input": case_text,
                "Prompt": prompt, "Parser JSON": "", "Structured result JSON": "",
                "Activated rule IDs": "", "Raw output": "", "Error": "",
                "Detected case language": "", "Initial language match": "",
                "Initial numeric fidelity": "", "Verbalizer retry count": "",
                "Final language match": "", "Final numeric fidelity": "",
            }
            if args.run:
                print(f"[{counter}/{total}] running {case_id} {system}", flush=True)
                try:
                    if system == "proposed_full_system":
                        (
                            raw_parser, structured, prompt, answer, required_language,
                            initial_language_match, initial_numeric_match, retry_count,
                            final_language_match, final_numeric_match,
                        ) = proposed_run(client, config, case_text)
                        row.update({
                            "Prompt": prompt,
                            "Parser JSON": raw_parser,
                            "Structured result JSON": json.dumps(structured, ensure_ascii=False),
                            "Activated rule IDs": ",".join(structured["activated_rule_ids"]),
                            "Raw output": answer,
                            "Detected case language": required_language,
                            "Initial language match": initial_language_match,
                            "Initial numeric fidelity": initial_numeric_match,
                            "Verbalizer retry count": retry_count,
                            "Final language match": final_language_match,
                            "Final numeric fidelity": final_numeric_match,
                            "Status": "completed",
                        })
                    else:
                        row["Raw output"] = call_llm(client, config, prompt, 0.1)
                        row["Status"] = "completed"
                except Exception as exc:
                    row["Status"] = "error"
                    row["Error"] = f"{type(exc).__name__}: {exc}"
                    print(f"[{counter}/{total}] error {case_id} {system}: {exc}", flush=True)
            rows.append(row)
            write_rows(args.output, rows)
            if args.run and row["Status"] == "error":
                consecutive_errors += 1
            else:
                consecutive_errors = 0
            if args.max_consecutive_errors and consecutive_errors >= args.max_consecutive_errors:
                raise RuntimeError(
                    f"Stopped after {consecutive_errors} consecutive API errors. "
                    "Completed rows remain resumable."
                )
            if args.run and args.sleep:
                time.sleep(args.sleep)
    print(f"Wrote {len(rows)} rows to {args.output} ({'API run' if args.run else 'prompt dry-run'}).")


if __name__ == "__main__":
    main()
