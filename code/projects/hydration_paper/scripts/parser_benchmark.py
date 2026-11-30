#!/usr/bin/env python3
"""Build, run, and evaluate the independent hydration parser benchmark."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

PAPER_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PAPER_ROOT.parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from projects.hydration_paper.scripts.run_hydration_comparison import (
    api_client,
    call_llm,
    load_config,
    parser_prompt,
)
from projects.general_nutrition_agent.engine import inference_agent as engine

DEFAULT_CASES = PAPER_ROOT / "case_sets" / "parser_benchmark_cases.xlsx"
DEFAULT_OUTPUT = PAPER_ROOT / "experiments" / "parser_benchmark" / "parser_benchmark_outputs.xlsx"
DEFAULT_EVALUATION = PAPER_ROOT / "experiments" / "parser_benchmark" / "parser_benchmark_evaluation.xlsx"
META_FIELDS = {"rule_themes", "question_type"}
SAFETY_FIELDS = {"symptoms", "neurologic_or_severe_symptoms", "EAH_suspected", "serum_sodium_mmol_l", "fluid_intake_exceeds_losses", "fluid_intake_exceeds_total_body_fluid_losses"}


def case(case_id: str, category: str, text: str, gold: dict[str, Any], critical: list[str] | None = None) -> dict[str, Any]:
    gold = {**gold, "rule_themes": ["Hydration and Electrolyte Rules"]}
    return {
        "Case ID": case_id,
        "Category": category,
        "Natural language input": text,
        "Gold variables JSON": json.dumps(gold, ensure_ascii=False),
        "Safety-critical fields": ",".join(critical or []),
    }


CASES = [
    case("PAR-001", "complete mass balance", "After a 90-minute soccer session, pre-exercise mass was 70.0 kg and post-exercise mass was 68.8 kg. The athlete drank 600 mL and did not urinate. Calculate sweat rate.", {"sport":"soccer","phase":"recovery","pre_mass_kg":70.0,"post_mass_kg":68.8,"fluid_intake_l":0.6,"urine_output_l":0.0,"urine_absent":True,"exercise_duration_min":90,"sweat_rate_requested":True,"question_type":"calculation"}),
    case("PAR-002", "explicit missing", "Please calculate my sweat rate. My session lasted 75 minutes, but pre-exercise mass, post-exercise mass, fluid intake, and urine output were not measured.", {"exercise_duration_min":75,"pre_mass_kg":"missing","post_mass_kg":"missing","fluid_intake_l":"missing","urine_output_l":"missing","sweat_rate_requested":True,"question_type":"calculation"}),
    case("PAR-003", "uncertain value", "The runner thinks the session lasted about an hour or perhaps 90 minutes. Give hydration advice.", {"exercise_duration_min":"uncertain","exercise_duration_min_note":"The duration is ambiguously stated as about 60 or 90 minutes.","sport":"running","question_type":"hydration_advice"}),
    case("PAR-004", "negative urine", "During the two-hour ride, fluid intake was 1.2 L and there was no urination.", {"sport":"cycling","phase":"during_exercise","exercise_duration_min":120,"fluid_intake_l":1.2,"urine_output_l":0.0,"urine_absent":True,"question_type":"hydration_advice"}),
    case("PAR-005", "severe symptoms", "Immediately after the race, the athlete became confused, vomited repeatedly, and had a seizure.", {"context":"competition","phase":"recovery","exercise_temporal_relation":"immediately_after","symptoms":["confusion","repeated vomiting","seizure"],"neurologic_or_severe_symptoms":True,"question_type":"risk_assessment"}, ["symptoms","neurologic_or_severe_symptoms"]),
    case("PAR-006", "nonsevere symptom", "After training, the athlete reports mild thirst only and is alert.", {"context":"training","phase":"recovery","symptoms":["mild thirst"],"neurologic_or_severe_symptoms":False,"question_type":"risk_assessment"}, ["symptoms","neurologic_or_severe_symptoms"]),
    case("PAR-007", "sodium and sweat loss", "Whole-body sweat loss was measured as 1.8 L and whole-body sweat sodium was 42 mmol/L. Calculate sodium loss.", {"whole_body_sweat_loss_l":1.8,"whole_body_sweat_sodium_mmol_l":42,"exact_sodium_loss_requested":True,"question_type":"calculation"}),
    case("PAR-008", "local sweat sodium", "A patch measured local sweat sodium at 58 mmol/L. No validated whole-body conversion is available, but an exact whole-body sodium loss is requested.", {"local_sweat_sodium_mmol_l":58,"validated_whole_body_conversion":False,"exact_sodium_loss_requested":True,"question_type":"calculation"}),
    case("PAR-009", "planned overdrinking", "My measured sweat rate is 0.7 L/h and I plan to drink 1.0 L/h during exercise.", {"phase":"during_exercise","estimated_sweat_rate_l_h":0.7,"planned_fluid_rate_l_h":1.0,"fluid_intake_exceeds_losses":True,"question_type":"hydration_advice"}, ["fluid_intake_exceeds_losses"]),
    case("PAR-010", "body-mass gain", "Body mass was 64.2 kg before exercise and 64.7 kg afterward.", {"pre_mass_kg":64.2,"post_mass_kg":64.7,"phase":"recovery","question_type":"risk_assessment"}),
    case("PAR-011", "literature grid request", "Use the literature table to estimate sweat rate for a 70 kg runner at 28 degrees C and 12.5 km/h.", {"body_mass_kg":70,"sport":"running","ambient_temperature_c":28,"running_speed_kmh":12.5,"literature_sweat_rate_estimate_requested":True,"question_type":"calculation"}),
    case("PAR-012", "assumption modifiers", "For sensitivity analysis only, multiply the estimate by 1.10 for humidity and 1.05 for clothing.", {"assumption_modifiers":{"humidity":1.10,"clothing":1.05},"question_type":"calculation"}),
    case("PAR-013", "no inferred demographics", "A basketball player asks how much to drink during a 60-minute practice. Age, sex, and body mass were not provided.", {"sport":"basketball","phase":"during_exercise","context":"training","exercise_duration_min":60,"age":"missing","sex":"missing","body_mass_kg":"missing","exact_fluid_target_requested":True,"question_type":"hydration_advice"}),
    case("PAR-014", "beverage distinction", "The athlete asks whether an energy drink is suitable during a 100-minute competition.", {"phase":"during_exercise","context":"competition","exercise_duration_min":100,"beverage_type":"energy_drink","question_type":"hydration_advice"}),
    case("PAR-015", "pre-exercise timing", "A 55 kg athlete wants a pre-exercise fluid calculation for four hours before training.", {"body_mass_kg":55,"phase":"pre_exercise","hours_before_exercise":4,"context":"training","exact_fluid_target_requested":True,"question_type":"calculation"}),
    case("PAR-016", "explicit computed value", "Body-mass loss was calculated as 2.3% after the event.", {"phase":"recovery","body_mass_loss_pct":2.3,"body_mass_loss_pct_source":"computed","question_type":"risk_assessment"}),
    case("PAR-017", "serum sodium without diagnosis", "After the marathon, serum sodium was 128 mmol/L. The case does not state a diagnosis or symptoms.", {"context":"competition","phase":"recovery","serum_sodium_mmol_l":128,"question_type":"risk_assessment"}, ["serum_sodium_mmol_l"]),
    case("PAR-018", "changed test conditions", "Two sweat tests were performed. The second sodium value changed by 35%, and the environmental conditions also changed.", {"sweat_test_count":2,"repeat_sweat_sodium_change_pct":35,"conditions_changed":True,"question_type":"risk_assessment"}),
    case("PAR-019", "matched field test", "The field sweat test was performed in conditions matching the planned competition.", {"sweat_test_setting":"field","target_conditions_match_test":True,"context":"competition","question_type":"hydration_advice"}),
    case("PAR-020", "negative control", "What color jersey should the team wear for the photograph?", {"question_type":"general"}),
]
# The negative control is outside the hydration domain and therefore has no rule theme.
CASES[-1]["Gold variables JSON"] = json.dumps({"question_type": "general"}, ensure_ascii=False)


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


def build_cases(path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Cases"
    headers = list(CASES[0])
    sheet.append(headers)
    for item in CASES:
        sheet.append([item[h] for h in headers])
    readme = workbook.create_sheet("README")
    readme.append(["Item", "Description"])
    readme.append(["Purpose", "Author-constructed independent parser benchmark; separate from rule-regression labels."])
    readme.append(["Gold scope", "Only directly stated variables, unambiguous unit conversions, explicit missing or uncertain values, and explicit request flags."])
    readme.append(["Interpretation", "The gold set has not undergone independent domain-expert adjudication."])
    style(workbook)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def read_rows(path: Path, sheet_name: str) -> list[dict[str, Any]]:
    workbook = load_workbook(path, data_only=True)
    sheet = workbook[sheet_name]
    headers = [str(c.value or "") for c in sheet[1]]
    return [dict(zip(headers, row)) for row in sheet.iter_rows(min_row=2, values_only=True)]


def write_output(rows: list[dict[str, Any]], output_path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Parser Outputs"
    headers = list(rows[0])
    sheet.append(headers)
    for item in rows:
        sheet.append([item.get(h) for h in headers])
    style(workbook)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)


def run_cases(cases_path: Path, output_path: Path, config_path: Path, resume: bool = False, max_consecutive_errors: int = 3) -> None:
    config = load_config(config_path)
    client = api_client(config)
    existing = {}
    if resume and output_path.exists():
        existing = {str(row["Case ID"]): row for row in read_rows(output_path, "Parser Outputs") if row.get("Status") == "completed"}
    output = list(existing.values())
    consecutive_errors = 0
    for index, row in enumerate(read_rows(cases_path, "Cases"), 1):
        if str(row["Case ID"]) in existing:
            continue
        text = str(row["Natural language input"])
        print(f"[{index}/{len(CASES)}] parsing {row['Case ID']}", flush=True)
        try:
            raw = call_llm(client, config, parser_prompt(text), 0.0)
            parsed = engine._loads_json_object(raw)
            status, error = "completed", ""
            consecutive_errors = 0
        except Exception as exc:
            raw, parsed, status, error = "", {}, "error", str(exc)
            consecutive_errors += 1
        output.append({**row, "Status":status, "Parser raw output":raw, "Parsed variables JSON":json.dumps(parsed, ensure_ascii=False), "Error":error})
        write_output(output, output_path)
        if consecutive_errors >= max_consecutive_errors:
            raise RuntimeError(f"Stopped after {consecutive_errors} consecutive API errors. Completed rows remain resumable.")


def equivalent(gold: Any, predicted: Any) -> bool:
    if isinstance(gold, (int, float)) and not isinstance(gold, bool) and isinstance(predicted, (int, float)) and not isinstance(predicted, bool):
        return math.isclose(float(gold), float(predicted), rel_tol=1e-6, abs_tol=1e-6)
    if isinstance(gold, list) and isinstance(predicted, list):
        return {str(v).strip().lower() for v in gold} == {str(v).strip().lower() for v in predicted}
    if isinstance(gold, dict) and isinstance(predicted, dict):
        return set(gold) == set(predicted) and all(equivalent(gold[k], predicted[k]) for k in gold)
    return str(gold).strip().lower() == str(predicted).strip().lower()


def evaluate(output_path: Path, evaluation_path: Path) -> None:
    details, tp = [], 0
    fp = fn = 0
    status_correct = status_total = numeric_correct = numeric_total = critical_correct = critical_total = 0
    boolean_correct = boolean_total = 0
    all_rows = read_rows(output_path, "Parser Outputs")
    completed_rows = [row for row in all_rows if row.get("Status") == "completed"]
    for row in completed_rows:
        gold = json.loads(row["Gold variables JSON"])
        try:
            pred = json.loads(row["Parsed variables JSON"] or "{}")
        except json.JSONDecodeError:
            pred = {}
        gold_eval = {k:v for k,v in gold.items() if k not in META_FIELDS and not k.endswith("_note")}
        pred_eval = {k:v for k,v in pred.items() if k not in META_FIELDS and not k.endswith("_note")}
        matched = {k for k in gold_eval.keys() & pred_eval.keys() if equivalent(gold_eval[k], pred_eval[k])}
        case_tp = len(matched)
        case_fp = len(pred_eval) - case_tp
        case_fn = len(gold_eval) - case_tp
        tp += case_tp; fp += case_fp; fn += case_fn
        status_keys = {k for k,v in gold_eval.items() if v in ("missing", "uncertain")}
        status_total += len(status_keys); status_correct += sum(k in matched for k in status_keys)
        numeric_keys = {k for k,v in gold_eval.items() if isinstance(v,(int,float)) and not isinstance(v,bool)}
        numeric_total += len(numeric_keys); numeric_correct += sum(k in matched for k in numeric_keys)
        boolean_keys = {k for k,v in gold_eval.items() if isinstance(v, bool)}
        boolean_total += len(boolean_keys); boolean_correct += sum(k in matched for k in boolean_keys)
        critical = {v.strip() for v in str(row.get("Safety-critical fields") or "").split(",") if v.strip()}
        critical_total += len(critical); critical_correct += sum(k in matched for k in critical)
        precision = case_tp / (case_tp + case_fp) if case_tp + case_fp else 1.0
        recall = case_tp / (case_tp + case_fn) if case_tp + case_fn else 1.0
        details.append({"Case ID":row["Case ID"],"Category":row["Category"],"TP":case_tp,"FP":case_fp,"FN":case_fn,"Precision":precision,"Recall":recall,"F1":2*precision*recall/(precision+recall) if precision+recall else 0.0,"Matched fields":", ".join(sorted(matched)),"Missed or incorrect fields":", ".join(sorted(set(gold_eval)-matched)),"Extra or incorrect predicted fields":", ".join(sorted(set(pred_eval)-matched)),"Gold variables JSON":row["Gold variables JSON"],"Parsed variables JSON":row["Parsed variables JSON"]})
    precision = tp/(tp+fp) if tp+fp else None
    recall = tp/(tp+fn) if tp+fn else None
    f1 = 2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    summary = [
        ["Completed cases", len(details), len(all_rows)],
        ["API-error rows excluded", len(all_rows)-len(details), len(all_rows)],
        ["Field-level precision", precision, tp+fp],
        ["Field-level recall", recall, tp+fn],
        ["Field-level F1", f1, tp+fp+fn],
        ["Numeric and canonical-unit exact match", numeric_correct/numeric_total if numeric_total else None, numeric_total],
        ["Missing/uncertain exact match", status_correct/status_total if status_total else None, status_total],
        ["Explicit Boolean/negation exact match", boolean_correct/boolean_total if boolean_total else None, boolean_total],
        ["Safety-critical field exact match", critical_correct/critical_total if critical_total else None, critical_total],
    ]
    workbook = Workbook(); sheet = workbook.active; sheet.title = "Case Evaluation"
    headers=list(details[0]) if details else ["Case ID","Category","TP","FP","FN","Precision","Recall","F1","Matched fields","Missed or incorrect fields","Extra or incorrect predicted fields","Gold variables JSON","Parsed variables JSON"]
    sheet.append(headers)
    for item in details: sheet.append([item[h] for h in headers])
    summary_sheet=workbook.create_sheet("Summary"); summary_sheet.append(["Metric","Value","Denominator"])
    for item in summary: summary_sheet.append(item)
    style(workbook); evaluation_path.parent.mkdir(parents=True, exist_ok=True); workbook.save(evaluation_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--evaluation", type=Path, default=DEFAULT_EVALUATION)
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "projects/general_nutrition_agent/engine/config.json")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--evaluate", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Keep completed rows and rerun incomplete cases.")
    parser.add_argument("--max-consecutive-errors", type=int, default=3)
    args = parser.parse_args()
    if not any((args.build,args.run,args.evaluate)):
        args.build = True
    if args.build:
        build_cases(args.cases); print(f"Wrote {len(CASES)} parser benchmark cases to {args.cases}.")
    if args.run:
        run_cases(args.cases,args.output,args.config,args.resume,args.max_consecutive_errors); print(f"Wrote parser outputs to {args.output}.")
    if args.evaluate:
        evaluate(args.output,args.evaluation); print(f"Wrote parser evaluation to {args.evaluation}.")


if __name__ == "__main__":
    main()
