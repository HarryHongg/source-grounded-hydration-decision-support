"""Build the auditable hydration and electrolyte rule-base artifacts."""

from __future__ import annotations

import json
import csv
from pathlib import Path


PAPER_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_BASE_DIR = PAPER_ROOT / "knowledge_base"
RULES_PATH = KNOWLEDGE_BASE_DIR / "hydration_electrolyte_rules.json"
ACTIVE_RULES_PATH = KNOWLEDGE_BASE_DIR / "hydration_runtime_rule_index.json"
INDEX_PATH = KNOWLEDGE_BASE_DIR / "hydration_electrolyte_rule_index.json"
MARKDOWN_PATH = KNOWLEDGE_BASE_DIR / "hydration_electrolyte_rules.md"
TABLE4_PATH = PAPER_ROOT / "data" / "acsm_table4_sweat_rates.csv"


SOURCES = {
    "ACSM_2007": {
        "citation": "Sawka MN, Burke LM, Eichner ER, et al. Exercise and Fluid Replacement. Med Sci Sports Exerc. 2007;39(2):377-390.",
        "file": "sources/Exercise and fluid replacement.pdf",
        "url": "https://doi.org/10.1249/mss.0b013e31802ca597",
        "source_type": "position stand",
        "population": "physically active people and athletes; includes child-specific discussion",
    },
    "NATA_2017": {
        "citation": "McDermott BP, Anderson SA, Armstrong LE, et al. National Athletic Trainers' Association Position Statement: Fluid Replacement for the Physically Active. J Athl Train. 2017;52(9):877-895.",
        "file": "sources/attr-article-p877.pdf",
        "source_type": "position statement",
        "population": "physically active people, including youth and adolescents",
    },
    "EAH_2015": {
        "citation": "Hew-Butler T, Rosner MH, Fowkes-Godek S, et al. Statement of the 3rd International Exercise-Associated Hyponatremia Consensus Development Conference, Carlsbad, California, 2015. Br J Sports Med. 2015;49(22):1432-1446. doi:10.1136/bjsports-2015-095004.",
        "file": "sources/1432.full.pdf",
        "source_type": "international consensus statement",
        "population": "exercise participants, especially prolonged-event participants",
    },
    "NOAKES_2005": {
        "citation": "Noakes TD, Sharwood K, Speedy D, et al. Three independent biological mechanisms cause exercise-associated hyponatremia. Proc Natl Acad Sci USA. 2005;102(51):18550-18555.",
        "file": "sources/pnas-0509096102.pdf",
        "source_type": "observational mechanistic study",
        "population": "2,135 weighed endurance-event performances",
    },
    "BAKER_2016": {
        "citation": "Baker LB. Sweat Testing Methodology in the Field: Challenges and Best Practices. Sports Science Exchange. 2016;29(161):1-6.",
        "file": "sources/baker_sse_161.pdf",
        "source_type": "methods review and professional guidance",
        "population": "athletes",
    },
    "LY_2023": {
        "citation": "Ly NQ, Hamstra-Wright KL, Horswill CA. Post-Exercise Rehydration in Athletes: Effects of Sodium and Carbohydrate in Commercial Hydration Beverages. Nutrients. 2023;15:4759.",
        "file": "sources/nutrients-15-04759.pdf",
        "source_type": "randomized double-blind clinical trial",
        "population": "26 adult athletes",
    },
    "AND_ACSM_2016": {
        "citation": "Thomas DT, Erdman KA, Burke LM. Nutrition and Athletic Performance. Med Sci Sports Exerc. 2016;48(3):543-568.",
        "file": "sources/1730487489_Nutricao_Aplicada_Esporte.pdf",
        "source_type": "joint position statement",
        "population": "athletes",
    },
    "RING_2015": {
        "citation": "Ring M, Lohmueller C, Rauh M, Eskofier BM. On Sweat Analysis for Quantitative Estimation of Dehydration during Physical Exercise. Proc IEEE EMBC. 2015:7011-7014.",
        "file": "sources/On_sweat_analysis_for_quantitative_estimation_of_dehydration_during_physical_exercise.pdf",
        "source_type": "controlled exercise measurement study",
        "population": "10 healthy adult men",
    },
    "BELVAL_2019": {
        "citation": "Belval LN, Hosokawa Y, Casa DJ, et al. Practical Hydration Solutions for Sports. Nutrients. 2019;11(7):1550.",
        "file": None,
        "url": "https://pubmed.ncbi.nlm.nih.gov/31324008/",
        "source_type": "multidisciplinary narrative review and practical framework",
        "population": "athletes and physically active people across sports and environments",
    },
    "BARLEY_2020": {
        "citation": "Barley OR, Chapman DW, Abbiss CR. Reviewing the current methods of assessing hydration in athletes. J Int Soc Sports Nutr. 2020;17:52.",
        "file": None,
        "url": "https://pubmed.ncbi.nlm.nih.gov/33126891/",
        "source_type": "hydration-assessment methods review",
        "population": "athletes",
    },
    "KENEFICK_2018": {
        "citation": "Kenefick RW. Drinking Strategies: Planned Drinking Versus Drinking to Thirst. Sports Med. 2018;48(Suppl 1):31-37.",
        "file": None,
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5790864/",
        "source_type": "critical review",
        "population": "healthy exercising adults across varied exercise contexts",
    },
    "GOULET_2013": {
        "citation": "Goulet EDB. Effect of exercise-induced dehydration on endurance performance: evaluating the impact of exercise protocols on outcomes using a meta-analytic procedure. Br J Sports Med. 2013;47(11):679-686.",
        "file": None,
        "url": "https://pubmed.ncbi.nlm.nih.gov/22763119/",
        "source_type": "systematic review and meta-analysis",
        "population": "healthy adult endurance-exercise participants",
    },
    "NUCCIO_2017": {
        "citation": "Nuccio RP, Barnes KA, Carter JM, Baker LB. Fluid Balance in Team Sport Athletes and the Effect of Hypohydration on Cognitive, Technical, and Physical Performance. Sports Med. 2017;47:1951-1982.",
        "file": None,
        "url": "https://pubmed.ncbi.nlm.nih.gov/28508338/",
        "source_type": "sports-specific review",
        "population": "team-sport athletes",
    },
}


def condition(var: str, op: str, value):
    return {"var": var, "op": op, "value": value}


def advisory(effect: str, message: str):
    return {"kind": "advisory", "effect": effect, "message": message}


def constraint(target: str, violation_operator: str, safe_operator: str, value, unit: str, effect: str, message: str, dependencies=None, recommendation=True):
    return {
        "kind": "constraint",
        "target": target,
        "violation_operator": violation_operator,
        "safe_operator": safe_operator,
        "value": value,
        "unit": unit,
        "dependencies": dependencies or [],
        "recommendation": recommendation,
        "effect": effect,
        "message": message,
    }


def formula(target: str, expression: str, unit: str, dependencies: list[str], message: str):
    return {
        "kind": "formula",
        "target": target,
        "expression": expression,
        "unit": unit,
        "dependencies": dependencies,
        "effect": "INFO",
        "message": message,
    }


def rule(rule_id, name, rule_type, condition_raw, conditions, action_raw, actions, variables):
    return {
        "rule_id": rule_id,
        "name": name,
        "type": rule_type,
        "theme": "Hydration and Electrolyte Rules",
        "condition_raw": condition_raw,
        "conditions": conditions,
        "action_raw": action_raw,
        "vars": variables,
        "actions": actions,
    }


RULES = [
    rule("HYE-001", "Pre-exercise fluid intake four hours before activity", "SOFT", "phase = pre_exercise AND hours_before_exercise >= 4 AND body_mass_kg is a known number", [condition("phase", "=", "pre_exercise"), condition("hours_before_exercise", ">=", 4), condition("body_mass_kg", "available_number", None)], "Recommend approximately 5-7 mL/kg fluid, consumed slowly; compute only when measured body mass is available", [formula("pre_exercise_fluid_ml_range", "body_mass_kg * [5, 7]", "mL", ["body_mass_kg"], "A practical starting range at least four hours before exercise is approximately 5-7 mL/kg, consumed slowly.")], ["phase", "hours_before_exercise", "body_mass_kg"]),
    rule("HYE-002", "Additional pre-exercise fluid when hydration remains inadequate", "SOFT", "phase = pre_exercise AND initial_pre_exercise_hydration_completed = true AND 1.5 <= hours_before_exercise <= 2.5 [author-defined operational window for about 2 h] AND (urine_absent = true OR urine_concentrated = true) AND body_mass_kg is a known number", [condition("phase", "=", "pre_exercise"), condition("initial_pre_exercise_hydration_completed", "=", True), condition("hours_before_exercise", ">=", 1.5), condition("hours_before_exercise", "<=", 2.5), {"or_group": [condition("urine_absent", "=", True), condition("urine_concentrated", "=", True)]}, condition("body_mass_kg", "available_number", None)], "Recommend approximately 3-5 mL/kg additional fluid, consumed slowly, when measured body mass is available", [formula("additional_pre_exercise_fluid_ml_range", "body_mass_kg * [3, 5]", "mL", ["body_mass_kg"], "After the initial hydration step, when urine remains absent or concentrated, approximately 3-5 mL/kg additional fluid may be consumed slowly about two hours before exercise. The 1.5-2.5 h trigger window is an author-defined operationalization of 'about 2 h'.")], ["phase", "initial_pre_exercise_hydration_completed", "hours_before_exercise", "urine_absent", "urine_concentrated", "body_mass_kg"]),
    rule("HYE-003", "Exact pre-exercise target requires measured body mass", "HARD", "phase = pre_exercise AND body_mass_kg is missing or uncertain", [condition("phase", "=", "pre_exercise"), condition("body_mass_kg", "unavailable", None)], "Do not calculate an exact mL target; request measured body mass", [advisory("WARN", "Provide the mL/kg guidance and request measured body mass before calculating an exact volume.")], ["phase", "body_mass_kg"]),
    rule("HYE-004", "Estimate whole-body sweat loss from mass balance", "HARD", "pre_mass_kg, post_mass_kg, fluid_intake_l, and urine_output_l are known numbers", [condition("pre_mass_kg", "available_number", None), condition("post_mass_kg", "available_number", None), condition("fluid_intake_l", "available_number", None), condition("urine_output_l", "available_number", None)], "whole_body_sweat_loss_l = pre_mass_kg - post_mass_kg + fluid_intake_l - urine_output_l; flag potential non-sweat mass-loss correction for exercise >2-3 h, high intensity, or dry conditions", [formula("whole_body_sweat_loss_l", "pre_mass_kg - post_mass_kg + fluid_intake_l - urine_output_l", "L", ["pre_mass_kg", "post_mass_kg", "fluid_intake_l", "urine_output_l"], "Correct body-mass change for measured fluid intake and urine output. Respiratory water loss and substrate-oxidation mass loss can require additional correction, particularly during exercise longer than about 2-3 hours, high-intensity exercise, or dry conditions."), advisory("INFO", "For exercise longer than about 2-3 hours, high-intensity exercise, or dry conditions, treat the uncorrected mass-balance value cautiously and consider respiratory-water and substrate-oxidation corrections when valid inputs and methods are available.")], ["pre_mass_kg", "post_mass_kg", "fluid_intake_l", "urine_output_l"]),
    rule("HYE-005", "Calculate whole-body sweat rate", "HARD", "whole_body_sweat_loss_l is computed AND duration_h > 0", [condition("whole_body_sweat_loss_l", "!=", "missing"), condition("duration_h", ">", 0)], "whole_body_sweat_rate_l_h = whole_body_sweat_loss_l / duration_h", [formula("whole_body_sweat_rate_l_h", "whole_body_sweat_loss_l / duration_h", "L/h", ["whole_body_sweat_loss_l", "duration_h"], "Sweat rate is sweat loss divided by exercise duration.")], ["whole_body_sweat_loss_l", "duration_h"]),
    rule("HYE-006", "Sweat-rate calculation requires complete measured inputs", "HARD", "sweat_rate_requested = true AND any required mass-balance input is missing or uncertain", [condition("sweat_rate_requested", "=", True), {"or_group": [condition("pre_mass_kg", "unavailable", None), condition("post_mass_kg", "unavailable", None), condition("fluid_intake_l", "unavailable", None), condition("urine_output_l", "unavailable", None), condition("duration_h", "unavailable", None)]}], "Do not output an exact sweat rate; request the missing measurements", [advisory("WARN", "An exact sweat rate requires pre- and post-exercise body mass, fluid intake, exercise duration, and urine output, including an explicit zero when no urination occurred.")], ["sweat_rate_requested", "pre_mass_kg", "post_mass_kg", "fluid_intake_l", "urine_output_l", "duration_h"]),
    rule("HYE-007", "Sweat tests are condition-specific", "SOFT", "sweat_test_available = true AND target_conditions differ from test_conditions", [condition("sweat_test_available", "=", True), condition("target_conditions_match_test", "=", False)], "Flag transfer uncertainty and recommend a test under relevant conditions", [advisory("WARN", "Interpret the result in the exercise intensity, environment, season, clothing, and equipment conditions in which it was measured.")], ["sweat_test_available", "target_conditions_match_test"]),
    rule("HYE-008", "Repeat sweat testing for personalization", "SOFT", "personalized_plan_requested = true AND sweat_test_count < 2", [condition("personalized_plan_requested", "=", True), condition("sweat_test_count", "<", 2)], "Treat a single test as provisional and repeat under relevant conditions", [advisory("INFO", "Use repeated tests across relevant training or competition conditions before treating the result as a stable personal value.")], ["personalized_plan_requested", "sweat_test_count"]),
    rule("HYE-010", "Avoid body-mass gain during exercise except when correcting an unavoidable pre-exercise deficit", "HARD", "phase = during_exercise AND body_mass_change_pct > 0 AND unavoidable_pre_exercise_fluid_deficit = false", [condition("phase", "=", "during_exercise"), condition("body_mass_change_pct", ">", 0), condition("unavoidable_pre_exercise_fluid_deficit", "=", False)], "Block advice that continues fluid loading; flag possible overdrinking", [advisory("BLOCK", "In the absence of a documented unavoidable pre-exercise fluid deficit, body-mass gain during exercise suggests intake exceeded losses and warrants immediate reassessment for overdrinking risk.")], ["phase", "body_mass_change_pct", "unavoidable_pre_exercise_fluid_deficit"]),
    rule("HYE-011", "Individualize drinking rate rather than applying one universal rate", "HARD", "phase = during_exercise AND universal_fixed_rate_proposed = true", [condition("phase", "=", "during_exercise"), condition("universal_fixed_rate_proposed", "=", True)], "Reject the universal rate and use measured sweat loss, body size, task, and environment", [advisory("BLOCK", "A single drinking rate is unsuitable across athletes and conditions; personalize the plan from measured losses and context.")], ["phase", "universal_fixed_rate_proposed"]),
    rule("HYE-012", "Bound planned intake by estimated total body fluid losses", "HARD", "phase = during_exercise AND fluid_intake_exceeds_total_body_fluid_losses = true", [condition("phase", "=", "during_exercise"), condition("fluid_intake_exceeds_total_body_fluid_losses", "=", True)], "Warn that intake exceeds estimated total body fluid losses", [advisory("WARN", "Planned intake should not exceed estimated total body fluid losses, including sweat, renal, and insensible losses, because net fluid gain increases exercise-associated hyponatremia risk.")], ["phase", "fluid_intake_exceeds_total_body_fluid_losses", "planned_fluid_rate_l_h", "estimated_total_body_fluid_loss_rate_l_h"]),
    rule("HYE-013", "Require complete measurements for exact sodium-loss estimates", "HARD", "exact_sodium_loss_requested = true AND (whole_body_sweat_loss_l or whole_body_sweat_sodium_mmol_l is missing or uncertain)", [condition("exact_sodium_loss_requested", "=", True), {"or_group": [condition("whole_body_sweat_loss_l", "unavailable", None), condition("whole_body_sweat_sodium_mmol_l", "unavailable", None)]}], "Do not estimate an exact sodium loss; request whole-body sweat loss and a valid whole-body sweat-sodium measurement", [advisory("WARN", "An exact sodium-loss estimate requires both whole-body sweat loss and a valid whole-body sweat-sodium concentration.")], ["exact_sodium_loss_requested", "whole_body_sweat_loss_l", "whole_body_sweat_sodium_mmol_l"]),
    rule("HYE-014", "Calculate sweat sodium loss when measurements are available", "HARD", "whole_body_sweat_loss_l and whole_body_sweat_sodium_mmol_l are known numbers", [condition("whole_body_sweat_loss_l", "available_number", None), condition("whole_body_sweat_sodium_mmol_l", "available_number", None)], "sweat_sodium_loss_mg = loss_l * concentration_mmol_l * 22.99", [formula("sweat_sodium_loss_mg", "whole_body_sweat_loss_l * whole_body_sweat_sodium_mmol_l * 22.99", "mg", ["whole_body_sweat_loss_l", "whole_body_sweat_sodium_mmol_l"], "Convert measured sodium amount from mmol to mg using 22.99 mg/mmol.")], ["whole_body_sweat_loss_l", "whole_body_sweat_sodium_mmol_l"]),
    rule("HYE-015", "Local sweat sodium is not automatically a whole-body value", "HARD", "local_sweat_sodium_mmol_l is a known number AND validated_whole_body_conversion = false", [condition("local_sweat_sodium_mmol_l", "available_number", None), condition("validated_whole_body_conversion", "=", False)], "Do not use the local value directly as whole-body concentration", [advisory("WARN", "Use a validated site-specific conversion and report the associated uncertainty before estimating whole-body sodium loss.")], ["local_sweat_sodium_mmol_l", "validated_whole_body_conversion"]),
    rule("HYE-016", "Reject sweat tests with uncontrolled mass-balance inputs", "HARD", "sweat_test_setting = field AND (fluid_intake_l or urine_output_l is missing or uncertain)", [condition("sweat_test_setting", "=", "field"), {"or_group": [condition("fluid_intake_l", "unavailable", None), condition("urine_output_l", "unavailable", None)]}], "Mark the test invalid for exact calculation", [advisory("BLOCK", "Repeat the test with fluid intake and any urine loss measured so that mass balance can be corrected.")], ["sweat_test_setting", "fluid_intake_l", "urine_output_l"]),
    rule("HYE-017", "Treat sweat-sodium differences within expected test variability cautiously", "SOFT", "repeat_sweat_sodium_change_pct <= 15 AND conditions_changed = false", [condition("repeat_sweat_sodium_change_pct", "<=", 15), condition("conditions_changed", "=", False)], "Do not automatically change the replacement plan", [advisory("INFO", "A small difference between tests may reflect normal day-to-day or methodological variability rather than a meaningful physiological change.")], ["repeat_sweat_sodium_change_pct", "conditions_changed"]),
    rule("HYE-018", "Consider carbohydrate-electrolyte beverages conditionally", "SOFT", "exercise_duration_min >= 60 AND (environment = hot OR sweat_loss = high OR carbohydrate_delivery_needed = true)", [condition("exercise_duration_min", ">=", 60), {"or_group": [condition("environment", "=", "hot"), condition("sweat_loss_category", "=", "high"), condition("carbohydrate_delivery_needed", "=", True)]}], "Consider a tolerated carbohydrate-electrolyte beverage; avoid presenting it as universally necessary", [advisory("INFO", "For prolonged or high-sweat exercise, a carbohydrate-electrolyte beverage may support fluid, electrolyte, and energy delivery when it is appropriate and tolerated.")], ["exercise_duration_min", "environment", "sweat_loss_category", "carbohydrate_delivery_needed"]),
    rule("HYE-019", "Water can be a suitable option for lower-demand sessions", "SOFT", "exercise_duration_min < 60 AND intensity in [low, moderate] AND environment in [normal, cold, warm] AND sweat_loss_category in [low, moderate]", [condition("exercise_duration_min", "<", 60), condition("intensity", "in", ["low", "moderate"]), condition("environment", "in", ["normal", "cold", "warm"]), condition("sweat_loss_category", "in", ["low", "moderate"])], "Allow water as the primary beverage while preserving individualized adjustment", [advisory("ALLOW", "Water is generally a practical primary option for a shorter, lower-demand session when major sweat or electrolyte losses are not expected.")], ["exercise_duration_min", "intensity", "environment", "sweat_loss_category"]),
    rule("HYE-020", "Use sodium-containing food or beverages to support fluid retention", "SOFT", "phase = recovery AND meaningful_sweat_loss = true", [condition("phase", "=", "recovery"), condition("meaningful_sweat_loss", "=", True)], "Recommend sodium-containing meals, snacks, or beverages without inventing an exact dose", [advisory("INFO", "Sodium-containing food or beverages can help replace sweat electrolyte losses, stimulate thirst, and retain consumed fluid during recovery.")], ["phase", "meaningful_sweat_loss"]),
    rule("HYE-021", "Prefer tested sodium-carbohydrate beverages over water alone when rapid retention matters", "SOFT", "phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true", [condition("phase", "=", "recovery"), condition("rapid_rehydration_needed", "=", True), condition("exercise_induced_dehydration", "=", True)], "Consider a suitable sodium-carbohydrate beverage within the tested context", [advisory("INFO", "When rapid recovery is required, the tested sodium- and carbohydrate-containing beverages may improve short-term fluid retention compared with water alone; this evidence does not directly test a food-plus-fluid strategy.")], ["phase", "rapid_rehydration_needed", "exercise_induced_dehydration"]),
    rule("HYE-022", "Do not generalize one commercial-beverage trial into a universal optimum", "HARD", "universal_optimal_beverage_claim = true", [condition("universal_optimal_beverage_claim", "=", True)], "Block the universal claim and describe the tested context", [advisory("BLOCK", "Beverage effects depend on formulation, replacement volume, exercise conditions, tolerance, and the athlete; report the evidence as conditional.")], ["universal_optimal_beverage_claim"]),
    rule("HYE-023", "Flag exercise-associated hyponatremia risk from overdrinking", "HARD", "fluid_intake_exceeds_total_body_fluid_losses = true", [condition("fluid_intake_exceeds_total_body_fluid_losses", "=", True)], "Block advice to continue aggressive drinking and flag EAH risk; exercise duration >4 h is an additional risk factor, not a required trigger", [advisory("BLOCK", "Fluid intake exceeding total body fluid losses is the principal modifiable risk for exercise-associated hyponatremia; stop escalating fluid intake and reassess promptly. Exercise longer than four hours further increases risk but is not required for this warning.")], ["fluid_intake_exceeds_total_body_fluid_losses"]),
    rule("HYE-024", "Sodium intake does not make overdrinking safe", "HARD", "fluid_intake_exceeds_total_body_fluid_losses = true AND sodium_consumed = true", [condition("fluid_intake_exceeds_total_body_fluid_losses", "=", True), condition("sodium_consumed", "=", True)], "Maintain the overdrinking warning", [advisory("BLOCK", "Consuming sodium does not remove the risk created by drinking beyond total body fluid losses.")], ["fluid_intake_exceeds_total_body_fluid_losses", "sodium_consumed"]),
    rule("HYE-025", "Escalate severe symptoms during or after exercise", "HARD", "(exercise_temporal_relation is during/immediately_after/within_24h OR phase = recovery) AND neurologic_or_severe_symptoms = true", [{"or_group": [condition("exercise_temporal_relation", "in", ["during", "immediately_after", "within_24h"]), condition("phase", "=", "recovery")]}, condition("neurologic_or_severe_symptoms", "=", True)], "Recommend urgent medical evaluation; avoid self-treatment dosing", [advisory("BLOCK", "Confusion, altered mental status, seizure, severe headache, repeated vomiting, respiratory distress, or reduced consciousness during or after exercise requires urgent medical assessment.")], ["exercise_temporal_relation", "phase", "neurologic_or_severe_symptoms"]),
    rule("HYE-026", "Do not diagnose EAH from symptoms alone", "HARD", "EAH_suspected = true AND serum_sodium_mmol_l is missing", [condition("EAH_suspected", "=", True), condition("serum_sodium_mmol_l", "=", "missing")], "Label as suspected and require clinical assessment", [advisory("WARN", "Symptoms overlap with heat illness and other conditions; confirmation requires clinical evaluation and an appropriate sodium measurement.")], ["EAH_suspected", "serum_sodium_mmol_l"]),
    rule("HYE-027", "Recognize the diagnostic sodium threshold for EAH", "HARD", "exercise_temporal_relation is relevant AND serum_sodium_mmol_l < 135", [condition("exercise_temporal_relation", "in", ["during", "immediately_after", "within_24h"]), condition("serum_sodium_mmol_l", "<", 135)], "Flag confirmed biochemical EAH and route to clinical management", [advisory("BLOCK", "Serum sodium below 135 mmol/L during or within 24 hours after exercise meets the biochemical definition of exercise-associated hyponatremia and requires clinical management according to symptoms.")], ["exercise_temporal_relation", "serum_sodium_mmol_l"]),
    rule("HYE-028", "Qualify adult rapid-rehydration evidence for adolescents", "HARD", "user_type = adolescent_athlete AND phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true", [condition("user_type", "=", "adolescent_athlete"), condition("phase", "=", "recovery"), condition("rapid_rehydration_needed", "=", True), condition("exercise_induced_dehydration", "=", True)], "Label the direct beverage-retention evidence as adult-derived and avoid unsupported adolescent-specific precision", [advisory("WARN", "The direct rapid-rehydration beverage evidence was obtained in adults; apply it cautiously to adolescents and avoid unsupported precision.")], ["user_type", "phase", "rapid_rehydration_needed", "exercise_induced_dehydration"]),
    rule("HYE-029", "Avoid automatically assigning adult sweat rates to children", "HARD", "user_type = child_or_prepubescent AND adult_sweat_rate_assumed = true", [condition("user_type", "=", "child_or_prepubescent"), condition("adult_sweat_rate_assumed", "=", True)], "Request individual measurement instead of applying the adult value", [advisory("BLOCK", "Children generally have lower absolute sweating rates; measure the athlete under relevant conditions before calculating a drinking target.")], ["user_type", "adult_sweat_rate_assumed"]),
    rule("HYE-030", "Escalate dehydration risk in hot conditions", "HARD", "environment = hot AND body_mass_loss_pct >= 2", [condition("environment", "=", "hot"), condition("body_mass_loss_pct", ">=", 2)], "Prioritize stopping or modifying exposure, cooling, rehydration assessment, and symptom screening", [advisory("BLOCK", "Dehydration at or above 2% body mass in heat increases physiological strain; modify exposure and assess promptly for heat-illness symptoms.")], ["environment", "body_mass_loss_pct"]),
    rule("HYE-031", "Calculate measured exercise-associated body-mass loss", "HARD", "pre_mass_kg and post_mass_kg are known numbers AND pre_mass_kg > 0", [condition("pre_mass_kg", ">", 0), condition("post_mass_kg", "available_number", None)], "body_mass_loss_pct = max(0, (pre_mass_kg - post_mass_kg) / pre_mass_kg * 100)", [formula("body_mass_loss_pct", "max(0, (pre_mass_kg - post_mass_kg) / pre_mass_kg * 100)", "%", ["pre_mass_kg", "post_mass_kg"], "Calculate measured body-mass loss relative to pre-exercise body mass.")], ["pre_mass_kg", "post_mass_kg"]),
    rule("HYE-032", "Review measured body-mass loss at or above approximately two percent in context", "HARD", "phase = during_exercise AND body_mass_loss_pct >= 2", [condition("phase", "=", "during_exercise"), condition("body_mass_loss_pct", ">=", 2)], "Treat the value as a context-sensitive review flag rather than a universal diagnosis or guaranteed impairment threshold", [advisory("WARN", "Measured body-mass loss has reached or exceeded approximately 2%. Reassess fluid replacement, environment, symptoms, exercise demands, measurement quality, and athlete goals while avoiding overdrinking; do not interpret this value alone as a diagnosis or guaranteed performance impairment.")], ["phase", "body_mass_loss_pct"]),
    rule("HYE-033", "Calculate an approximate rapid complete-rehydration starting volume from measured body-mass loss", "HARD", "phase = recovery AND rapid_rehydration_needed = true AND exercise_induced_dehydration = true AND body_mass_loss_kg > 0", [condition("phase", "=", "recovery"), condition("rapid_rehydration_needed", "=", True), condition("exercise_induced_dehydration", "=", True), condition("body_mass_loss_kg", ">", 0)], "rapid_rehydration_fluid_l ≈ body_mass_loss_kg * 1.5; consume progressively with adequate electrolytes rather than as one large bolus", [formula("rapid_rehydration_fluid_l", "body_mass_loss_kg * 1.5", "L", ["body_mass_loss_kg"], "For rapid and complete recovery from measured exercise-induced dehydration, use approximately 1.5 L per kilogram of body mass lost as a starting volume, consumed over time with adequate electrolytes rather than as one large bolus.")], ["phase", "rapid_rehydration_needed", "exercise_induced_dehydration", "body_mass_loss_kg"]),
    rule("HYE-034", "Retrieve an ACSM Table 4 grid value or calculate an author-defined exploratory interpolation", "SOFT", "literature_sweat_rate_estimate_requested = true AND table4_estimate_available = true", [condition("literature_sweat_rate_estimate_requested", "=", True), condition("table4_estimate_available", "=", True)], "Return an approximate ACSM grid value when inputs match the table; otherwise label bounded trilinear interpolation as author-defined and exploratory", [formula("table4_sweat_rate_l_h", "exact ACSM Table 4 lookup or author-defined bounded trilinear interpolation", "L/h", ["body_mass_kg", "ambient_temperature_c", "running_speed_kmh"], "An exact grid value is an approximate ACSM prediction. A between-grid result is an author-defined exploratory interpolation, not an ACSM-proposed or validated estimate. Preserve the method label, unknown individual variance, and priority of condition-matched personal measurement.")], ["literature_sweat_rate_estimate_requested", "body_mass_kg", "ambient_temperature_c", "running_speed_kmh", "table4_estimate_available"]),
    rule("HYE-035", "Withhold a numeric ACSM Table 4 estimate outside the published source domain", "HARD", "literature_sweat_rate_estimate_requested = true AND table4_estimate_status = outside_source_domain", [condition("literature_sweat_rate_estimate_requested", "=", True), condition("table4_estimate_status", "=", "outside_source_domain")], "Report the source boundaries and request a condition-relevant personal measurement", [advisory("BLOCK", "The request is outside the ACSM Table 4 domain of 50-90 kg, 18-28 degrees C, and 8.5-15 km/h running. Use a condition-relevant personal sweat test instead of presenting a numeric extrapolation as evidence-derived.")], ["literature_sweat_rate_estimate_requested", "body_mass_kg", "ambient_temperature_c", "running_speed_kmh", "table4_estimate_status"]),
    rule("HYE-036", "Label assumption-adjusted sweat-rate values as exploratory scenarios", "HARD", "assumption_scenario_only = true", [condition("assumption_scenario_only", "=", True)], "Keep the adjusted value separate from measured and literature-interpolated values", [advisory("WARN", "The multiplier-adjusted sweat rate is an assumption-based sensitivity scenario, not an empirically validated physiological estimate or an exact drinking target.")], ["assumption_scenario_only", "assumption_modifiers", "scenario_sweat_rate_l_h"]),
]


RULE_LAYERS = {
    "A_general_safety": {
        "HYE-003", "HYE-006", "HYE-010", "HYE-011", "HYE-012", "HYE-013",
        "HYE-015", "HYE-016", "HYE-022", "HYE-023", "HYE-024", "HYE-025",
        "HYE-026", "HYE-027", "HYE-030", "HYE-035", "HYE-036",
    },
    "B_measurement_and_calculation": {
        "HYE-004", "HYE-005", "HYE-007", "HYE-008", "HYE-014", "HYE-017",
        "HYE-031", "HYE-034",
    },
    "C_contextual_guidance": {
        "HYE-001", "HYE-002", "HYE-018", "HYE-019", "HYE-020", "HYE-021",
        "HYE-032", "HYE-033",
    },
    "D_population_safeguard": {"HYE-028", "HYE-029"},
}


GENERAL_STATEMENTS = {
    "HYE-001": "Begin exercise with an appropriate hydration plan; weight-based pre-exercise volumes are starting guidance when measured body mass and timing are available.",
    "HYE-002": "When pre-exercise hydration still appears inadequate, additional fluid may be considered using measured body mass and the remaining time before exercise.",
    "HYE-003": "Exact weight-based fluid volumes require a measured body mass.",
    "HYE-004": "Estimate whole-body sweat loss from measured mass balance rather than from an assumed population value.",
    "HYE-005": "Calculate sweat rate from measured whole-body sweat loss and exercise duration.",
    "HYE-006": "Withhold an exact sweat-rate result until all required mass-balance measurements are available.",
    "HYE-007": "Interpret a sweat test within the exercise, environment, clothing, equipment, and acclimatization conditions in which it was measured.",
    "HYE-008": "Use repeated condition-relevant sweat tests before treating a result as a stable personal value.",
    "HYE-010": "Avoid fluid intake that produces net body-mass gain during exercise, except when a documented unavoidable pre-exercise fluid deficit is being corrected.",
    "HYE-011": "Individualize drinking strategy instead of applying one universal fluid rate.",
    "HYE-012": "Balance prevention of excessive fluid loss against the risk of drinking beyond estimated total body fluid losses.",
    "HYE-013": "Exact sodium-loss estimates require both whole-body sweat loss and a valid whole-body sweat-sodium measurement.",
    "HYE-014": "Calculate sodium loss only from compatible whole-body sweat-volume and sweat-sodium measurements.",
    "HYE-015": "Do not treat a local sweat-electrolyte measurement as a whole-body value without a validated conversion.",
    "HYE-016": "An exact field mass-balance estimate requires measured fluid intake and urine output, including explicit zeros when appropriate.",
    "HYE-017": "Interpret modest differences between repeat sweat tests in light of expected biological and methodological variability.",
    "HYE-018": "Match beverage composition to exercise duration, environmental stress, sweat loss, energy needs, and tolerance.",
    "HYE-019": "Water is a practical primary option for many shorter, lower-demand sessions when major sweat and electrolyte losses are not expected.",
    "HYE-020": "During recovery from meaningful sweat loss, sodium-containing food or fluid can support electrolyte replacement, thirst, and fluid retention.",
    "HYE-021": "When rapid rehydration is needed, consider tolerated sodium- and carbohydrate-containing recovery options while preserving context and evidence limits.",
    "HYE-022": "Do not generalize the result of one tested commercial formulation into a universal best beverage.",
    "HYE-023": "Fluid intake beyond total body fluid losses increases exercise-associated hyponatremia risk; prolonged duration is an additional risk factor rather than a prerequisite.",
    "HYE-024": "Sodium consumption does not make overdrinking safe.",
    "HYE-025": "Severe neurologic or systemic symptoms during or after exercise require urgent clinical assessment.",
    "HYE-026": "Symptoms alone cannot confirm exercise-associated hyponatremia.",
    "HYE-027": "Interpret a serum sodium value below 135 mmol/L during or shortly after exercise within a clinical assessment pathway.",
    "HYE-028": "State when direct rapid-rehydration evidence comes from adults and is being extrapolated to an adolescent.",
    "HYE-029": "Do not assign an adult sweat-rate value to a child without individual measurement.",
    "HYE-030": "Escalate assessment when meaningful dehydration occurs in heat, while recognizing that body-mass loss alone does not diagnose heat illness.",
    "HYE-031": "Use measured pre- and post-exercise body mass to calculate exercise-associated body-mass loss.",
    "HYE-032": "Treat approximately 2% measured body-mass loss as a context-sensitive review flag, not a universal diagnosis or guaranteed impairment threshold.",
    "HYE-033": "When rapid and complete recovery from measured exercise-induced dehydration is required, calculate a starting fluid volume from measured body-mass loss and consume it progressively with adequate electrolytes.",
    "HYE-034": "When personal measurement is unavailable, an approximate ACSM Table 4 grid value can inform planning; any between-grid interpolation is an author-defined exploratory calculation.",
    "HYE-035": "A literature-derived Table 4 estimate remains inside the source domain; inputs outside that domain require individual measurement rather than unmarked numeric extrapolation.",
    "HYE-036": "Assumption-based multipliers support transparent sensitivity analysis and remain separate from measured or evidence-derived estimates.",
}


APPLICABILITY_OVERRIDES = {
    "HYE-001": {"exercise_context": ["pre_exercise"], "scope_note": "Operational starting guidance for generally healthy athletes; individual medical fluid restrictions take precedence."},
    "HYE-002": {"exercise_context": ["pre_exercise"], "scope_note": "Follow-up after the initial pre-exercise hydration step when urine remains absent or concentrated and measured body mass is available. The 1.5-2.5 h trigger is an author-defined operational window for the source wording 'about 2 h'."},
    "HYE-007": {"exercise_context": ["sweat_testing"], "scope_note": "Applies when a previous test is transferred to a different exercise or environmental condition."},
    "HYE-008": {"exercise_context": ["personalized_sweat_testing"], "scope_note": "Applies when a stable individualized estimate is requested."},
    "HYE-018": {"exercise_context": ["prolonged_or_high_demand_exercise"], "scope_note": "Conditional option rather than a universal requirement for sports drinks."},
    "HYE-019": {"exercise_context": ["shorter_lower_demand_exercise"], "scope_note": "Applies when intensity, environment, and expected sweat losses are all lower demand."},
    "HYE-020": {"exercise_context": ["post_exercise_recovery"], "scope_note": "General recovery principle after meaningful sweat loss; exact sodium dosing requires individual measurement."},
    "HYE-021": {"population": ["healthy_adult_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "scope_note": "Direct comparative beverage-retention evidence is adult and formulation specific."},
    "HYE-022": {"exercise_context": ["commercial_beverage_evidence"], "scope_note": "Prevents product-specific evidence from being generalized beyond the tested formulation and protocol."},
    "HYE-023": {"exercise_context": ["exercise"], "scope_note": "Applies whenever intake exceeds total body fluid losses; duration over four hours is an additional risk factor and symptom status determines urgency."},
    "HYE-025": {"population": ["physically_active_people"], "exercise_context": ["during_or_within_24h_after_exercise"], "scope_note": "Safety escalation applies across athlete groups and does not require a completed dehydration calculation."},
    "HYE-027": {"exercise_context": ["during_or_within_24h_after_exercise"], "scope_note": "Biochemical definition belongs within clinical assessment and management."},
    "HYE-028": {"population": ["adolescent_athletes"], "exercise_context": ["rapid_post_exercise_recovery"], "scope_note": "Applicability safeguard for extrapolating an adult direct trial to adolescents."},
    "HYE-029": {"population": ["children_or_prepubescent_athletes"], "exercise_context": ["sweat_rate_personalization"], "scope_note": "Age-specific safeguard; use individual measurement rather than an adult value."},
    "HYE-030": {"environment": ["hot"], "scope_note": "Heat-specific escalation; body-mass loss alone does not diagnose exertional heat illness."},
    "HYE-032": {"exercise_context": ["during_exercise"], "scope_note": "Monitoring flag whose interpretation varies with environment, protocol, symptoms, training status, goals, and measurement quality."},
    "HYE-033": {"exercise_context": ["rapid_post_exercise_recovery"], "scope_note": "Applies when rapid and complete recovery is required and body-mass loss has been measured; the calculated volume is a starting target, not a universal bolus prescription."},
    "HYE-034": {"population": ["physically_active_people_represented_by_the_source_table"], "exercise_context": ["running"], "environment": ["18_to_28_degrees_C_dry_bulb"], "scope_note": "Bounded to 50-90 kg and running at 8.5-15 km/h. Exact grid values are approximate source predictions; between-grid trilinear interpolation is author-defined, exploratory, and unvalidated. Individual variance was not reported, so condition-matched personal measurement has priority."},
    "HYE-035": {"exercise_context": ["running"], "scope_note": "Prevents an out-of-domain number from being presented as an ACSM-derived estimate."},
    "HYE-036": {"exercise_context": ["exploratory_sensitivity_analysis"], "scope_note": "Applies only when named positive multipliers are explicitly supplied; modifier values are assumptions rather than validated physiological effects."},
}


GENERAL_EVIDENCE = {
    "HYE-001": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-002": ["BELVAL_2019"],
    "HYE-003": ["BELVAL_2019"],
    "HYE-004": ["BARLEY_2020"],
    "HYE-005": ["BARLEY_2020"],
    "HYE-006": ["BARLEY_2020"],
    "HYE-007": ["BARLEY_2020", "BELVAL_2019"],
    "HYE-008": ["BARLEY_2020", "BELVAL_2019"],
    "HYE-010": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-011": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-012": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-013": ["BARLEY_2020"],
    "HYE-014": ["BARLEY_2020"],
    "HYE-015": ["BARLEY_2020"],
    "HYE-016": ["BARLEY_2020"],
    "HYE-017": ["BARLEY_2020"],
    "HYE-018": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-019": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-020": ["BELVAL_2019"],
    "HYE-021": ["BELVAL_2019"],
    "HYE-022": ["BELVAL_2019"],
    "HYE-023": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-024": ["BELVAL_2019", "KENEFICK_2018"],
    "HYE-025": ["BELVAL_2019"],
    "HYE-026": ["BELVAL_2019"],
    "HYE-027": ["BELVAL_2019"],
    "HYE-028": ["BELVAL_2019"],
    "HYE-029": ["BELVAL_2019"],
    "HYE-030": ["BELVAL_2019", "NUCCIO_2017"],
    "HYE-031": ["BARLEY_2020"],
    "HYE-032": ["GOULET_2013", "NUCCIO_2017", "KENEFICK_2018"],
    "HYE-033": ["ACSM_2007", "BELVAL_2019"],
    "HYE-034": ["ACSM_2007"],
    "HYE-035": ["ACSM_2007"],
    "HYE-036": ["ACSM_2007"],
}


def enrich_rule_schema() -> None:
    layer_by_id = {
        rule_id: layer
        for layer, rule_ids in RULE_LAYERS.items()
        for rule_id in rule_ids
    }
    for item in RULES:
        rule_id = item["rule_id"]
        applicability = {
            "population": ["physically_active_people"],
            "exercise_context": ["as_specified_by_trigger"],
            "environment": ["any"],
            "exclusions": ["medical_fluid_restriction_requires_clinician_guidance"],
            "scope_note": "Apply the executable trigger only when the stated measurements and context are available.",
        }
        applicability.update(APPLICABILITY_OVERRIDES.get(rule_id, {}))
        item.update({
            "schema_version": "2.0",
            "layer": layer_by_id[rule_id],
            "general_statement": GENERAL_STATEMENTS[rule_id],
            "applicability": applicability,
            "general_evidence_source_ids": GENERAL_EVIDENCE[rule_id],
        })


enrich_rule_schema()


EVIDENCE = {
    "HYE-001": [("ACSM_2007", "PDF p. 9; Hydration Before Exercise", "Recommends slowly drinking approximately 5-7 mL/kg at least four hours before exercise.")],
    "HYE-002": [("ACSM_2007", "PDF p. 9; Hydration Before Exercise", "After the initial hydration step, adds slowly consumed fluid at approximately 3-5 mL/kg about two hours before exercise when urine remains absent or concentrated.")],
    "HYE-003": [("ACSM_2007", "PDF p. 9; Hydration Before Exercise", "The recommendation is expressed per kilogram, making measured body mass a required calculation input.")],
    "HYE-004": [("BAKER_2016", "PDF pp. 2, 4-5; Equations and Practical Applications", "Defines field whole-body sweat loss using pre/post body mass corrected for intake and outputs, and identifies respiratory water and substrate-oxidation corrections as particularly relevant for exercise longer than about 2-3 hours, high intensity, or dry conditions.")],
    "HYE-005": [("BAKER_2016", "PDF pp. 2, 5; Equations and Practical Applications", "Defines whole-body sweating rate as whole-body sweat loss divided by exercise duration.")],
    "HYE-006": [("BAKER_2016", "PDF pp. 4-5; Table 3", "Requires measurement of body mass, fluid intake, and relevant urine loss for a valid field estimate.")],
    "HYE-007": [("BAKER_2016", "PDF pp. 4-6; Tables 3-4 and Summary", "States that test results apply to the specific exercise and environmental conditions used.")],
    "HYE-008": [("BAKER_2016", "PDF pp. 4-6; Tables 3-4 and Summary", "Recommends multiple tests in conditions relevant to training and competition.")],
    "HYE-010": [("NATA_2017", "PDF pp. 1-3, 6-7; Recommendations and EAH", "Advises avoiding exercise body-mass gain, while identifying an unavoidable pre-exercise fluid deficit as an exception."), ("NOAKES_2005", "PDF pp. 1-5; Results and Discussion", "Shows increasing EAH probability with exercise-associated weight gain.")],
    "HYE-011": [("ACSM_2007", "PDF pp. 2-4, 9-10; Sweat Losses and During Exercise", "Documents wide sweat-rate variation and rejects a single rate for all athletes."), ("NATA_2017", "PDF pp. 3-5; Fluid Needs", "Recommends individualized plans based on measured sweat rate and context.")],
    "HYE-012": [("ACSM_2007", "PDF pp. 9-10; Hydration During Exercise", "Shows that intake producing net body-mass gain can increase hyponatremia risk."), ("EAH_2015", "PDF pp. 3-5, 8-11; Etiology and Prevention", "Identifies drinking beyond total body fluid losses, including sweat, renal, and insensible losses, as the central modifiable cause of EAH.")],
    "HYE-013": [("BAKER_2016", "PDF pp. 1, 3-6", "Requires measured whole-body sweat loss and a valid whole-body sweat-sodium concentration for an exact sodium-loss estimate."), ("ACSM_2007", "PDF pp. 3-4; Sweat Composition", "Reports broad sweat-sodium variation driven by individual and contextual factors.")],
    "HYE-014": [("BAKER_2016", "PDF p. 5; Practical Applications", "Provides the calculation from sweat volume and whole-body sodium concentration, including mmol-to-mg conversion.")],
    "HYE-015": [("BAKER_2016", "PDF pp. 3-5; Regional Collection and Table 4", "Explains regional variation and the need for validated conversion from local to whole-body sodium concentration.")],
    "HYE-016": [("BAKER_2016", "PDF p. 5; Table 3", "Marks uncontrolled fluid intake or urine output as invalidating exact field sweat-loss estimates.")],
    "HYE-017": [("BAKER_2016", "PDF pp. 5-6; Practical Significance and Summary", "States that between-test differences may have practical significance when a change in conditions elicits sweating-rate changes greater than approximately 5% and sweat-sodium changes greater than approximately 15%.")],
    "HYE-018": [("ACSM_2007", "PDF p. 10; Hydration During Exercise", "Describes conditional use of sodium, potassium, and carbohydrate in prolonged hot-weather activity."), ("AND_ACSM_2016", "PDF pp. 14-15; Fluid and Electrolyte Guidance", "Links beverage composition to exercise duration, intensity, environment, and performance needs.")],
    "HYE-019": [("NATA_2017", "PDF p. 10; Fluid Replacement and Beverage Composition", "States that physical activity lasting less than one hour generally requires no substance other than water, while longer, intense, or extreme-environment activity may benefit from carbohydrate or electrolytes."), ("AND_ACSM_2016", "PDF pp. 14-15; Fluid and Electrolyte Guidance", "Supports matching beverage composition to the demands of the session rather than requiring sports drink use in every case."), ("ACSM_2007", "PDF p. 10; Hydration During Exercise", "Frames added carbohydrate and electrolytes as context dependent.")],
    "HYE-020": [("ACSM_2007", "PDF pp. 8-9; Diet and Pre-exercise Hydration", "States that meals and sodium-containing foods or beverages support electrolyte replacement, thirst, and fluid retention."), ("NATA_2017", "PDF pp. 9-12; Recovery", "Supports sodium-containing food and fluids as part of post-exercise recovery.")],
    "HYE-021": [("LY_2023", "PDF pp. 1, 7-10; Abstract, Results, Discussion", "Found greater 3.5-hour fluid retention for the tested sodium-carbohydrate ORS and sports drink than for water after exercise-induced dehydration; food-plus-fluid was not tested.")],
    "HYE-022": [("LY_2023", "PDF pp. 1-2, 10-12; Design, Discussion, Limitations", "Tests specific commercial formulations in adult men; commercial products prevented isolated comparisons of single functional ingredients and not all ingredients were compared.")],
    "HYE-023": [("EAH_2015", "PDF pp. 3-5, 8-11; Etiology and Prevention", "Identifies excessive hypotonic fluid intake relative to total body fluid losses as the primary preventable EAH driver without requiring prolonged exercise; duration over four hours is an additional risk factor."), ("NOAKES_2005", "PDF pp. 1-5", "Associates exercise weight gain and excess fluid consumption with lower serum sodium.")],
    "HYE-024": [("EAH_2015", "PDF pp. 4-5, 8-11; Etiology and Prevention", "Explains that sodium-containing fluids do not prevent EAH when intake remains excessive relative to losses.")],
    "HYE-025": [("EAH_2015", "PDF pp. 5-9; Clinical Classification and Treatment", "Lists neurologic and severe manifestations that require urgent clinical assessment and treatment."), ("NATA_2017", "PDF pp. 6-7; EAH", "Describes potentially fatal neurologic and pulmonary consequences of symptomatic EAH.")],
    "HYE-026": [("EAH_2015", "PDF pp. 2, 5-8; Definition and Differential Diagnosis", "Defines EAH biochemically and emphasizes symptom overlap with other exercise illnesses.")],
    "HYE-027": [("EAH_2015", "PDF pp. 1-2; Definition", "Defines EAH as serum or plasma sodium below 135 mmol/L during or up to 24 hours after exercise.")],
    "HYE-028": [("LY_2023", "PDF pp. 2-4; Participants and Methods", "The direct rapid-rehydration beverage-retention experiment recruited physically fit males aged 18-30 years, requiring transparent extrapolation for adolescents.")],
    "HYE-029": [("ACSM_2007", "PDF p. 8; Modifying Factors, Age", "States specifically that prepubescent children have lower sweating rates than adults."), ("NATA_2017", "PDF pp. 13-16; Special Populations", "States that whole-body sweat losses in children are lower than in adults and that children require different rehydration plans.")],
    "HYE-030": [("ACSM_2007", "PDF pp. 5-7; Dehydration and Health", "Links dehydration at approximately 2% body mass with increased physiological strain, especially in warm-hot environments."), ("NATA_2017", "PDF pp. 1-4; Recommendations", "Emphasizes heat-risk mitigation and maintaining body-water balance.")],
    "HYE-031": [("RING_2015", "PDF p. 2; Methods, TBW Loss", "Defines reference total-body-water loss from the difference between baseline and post-interval nude body mass under the controlled study assumptions."), ("NATA_2017", "PDF pp. 1-3; Recommendations", "Expresses exercise-associated hydration status relative to baseline body mass.")],
    "HYE-032": [("ACSM_2007", "PDF pp. 2, 6; Summary and Evidence Statements", "Sets prevention of excessive dehydration, commonly around 2% body-mass loss, as the during-exercise goal."), ("NATA_2017", "PDF pp. 1-3; Recommendations", "Targets body-mass change close to baseline and no greater than about 2% loss for safety and performance.")],
    "HYE-033": [("ACSM_2007", "Journal p. 386 (PDF p. 10); After Exercise recommendations", "Recommends approximately 1.5 L of fluid per kilogram of measured body-mass loss when rapid and complete recovery from excessive dehydration is needed, with fluid consumed over time and adequate electrolytes to support retention.")],
    "HYE-034": [("ACSM_2007", "Journal p. 384 (PDF p. 8); Table 4 and accompanying text", "Provides 24 approximate predicted sweat rates for 50, 70, and 90 kg runners at 8.5, 10, 12.5, and 15 km/h under 18 and 28 degrees C dry-bulb conditions. ACSM does not propose trilinear interpolation; any between-grid interpolation is author-defined and exploratory.")],
    "HYE-035": [("ACSM_2007", "Journal pp. 384-385 (PDF pp. 8-9); Table 4 discussion", "Bounds the predictions to the stated running conditions and notes that different activities, more extreme weather, and unique populations may have considerably different needs.")],
    "HYE-036": [("ACSM_2007", "Journal p. 384 (PDF p. 8); text preceding Table 4", "Identifies clothing, equipment, genetic predisposition, heat acclimatization, and training status as influences while Table 4 supplies no numeric adjustment coefficients for them; user-supplied multipliers therefore remain explicit assumptions.")],
}


EXPERT_REVIEW_REVISED_RULES = {
    "HYE-001", "HYE-002", "HYE-004", "HYE-010",
    "HYE-012", "HYE-021", "HYE-023", "HYE-034",
}


def validate() -> None:
    ids = [item["rule_id"] for item in RULES]
    if len(ids) != len(set(ids)):
        raise ValueError("Rule IDs must be unique")
    if set(ids) != set(EVIDENCE):
        raise ValueError("Every rule must have one evidence-index entry")
    if set(ids) != set(GENERAL_STATEMENTS):
        raise ValueError("Every rule must have one general statement")
    if set(ids) != set(GENERAL_EVIDENCE):
        raise ValueError("Every rule must have general-principle evidence")
    layer_ids = set().union(*RULE_LAYERS.values())
    if set(ids) != layer_ids:
        raise ValueError("Every rule must belong to exactly one declared layer")
    if sum(len(values) for values in RULE_LAYERS.values()) != len(layer_ids):
        raise ValueError("A rule appears in more than one layer")
    valid_kinds = {"constraint", "advisory", "formula", "requirement"}
    valid_effects = {"BLOCK", "WARN", "INFO", "ALLOW"}
    for item in RULES:
        if item.get("schema_version") != "2.0":
            raise ValueError(f"{item['rule_id']} has an unsupported schema version")
        if not item.get("general_statement") or not item.get("applicability"):
            raise ValueError(f"{item['rule_id']} lacks general or applicability metadata")
        if not item["actions"]:
            raise ValueError(f"{item['rule_id']} has no action")
        for action_item in item["actions"]:
            if action_item["kind"] not in valid_kinds:
                raise ValueError(f"Invalid action kind in {item['rule_id']}")
            if action_item.get("effect") not in valid_effects:
                raise ValueError(f"Invalid effect in {item['rule_id']}")
    for links in EVIDENCE.values():
        for source_id, _, _ in links:
            if source_id not in SOURCES:
                raise ValueError(f"Unknown source ID: {source_id}")
    for source_ids in GENERAL_EVIDENCE.values():
        for source_id in source_ids:
            if source_id not in SOURCES:
                raise ValueError(f"Unknown general evidence source ID: {source_id}")


def build_index():
    entries = []
    for item in RULES:
        links = []
        for source_id, locator, summary in EVIDENCE[item["rule_id"]]:
            source = SOURCES[source_id]
            links.append({
                "source_id": source_id,
                "source_file": source.get("file"),
                "source_url": source.get("url"),
                "locator": locator,
                "evidence_summary": summary,
                "source_type": source["source_type"],
                "source_population": source["population"],
            })
        general_links = []
        for source_id in item["general_evidence_source_ids"]:
            source = SOURCES[source_id]
            general_links.append({
                "source_id": source_id,
                "citation": source["citation"],
                "source_file": source.get("file"),
                "source_url": source.get("url"),
                "source_type": source["source_type"],
                "source_population": source["population"],
                "supports": "general principle and scope calibration",
            })
        entries.append({
            "rule_id": item["rule_id"],
            "rule_name": item["name"],
            "layer": item["layer"],
            "general_statement": item["general_statement"],
            "applicability": item["applicability"],
            "executable_trigger": item["condition_raw"],
            "executable_action": item["action_raw"],
            "general_principle_evidence_links": general_links,
            "executable_rule_evidence_links": links,
            "expert_review": {
                "reviewer": "Reviewer-01",
                "source_file": "editor_only/external_rule_review.xlsx",
                "original_decision": "Revise" if item["rule_id"] in EXPERT_REVIEW_REVISED_RULES else "Accept",
                "resolution": "Expert recommendation incorporated into the rule-base builder and regenerated artifacts on 2026-09-09.",
            },
            "audit_status": (
                "source-located; reviewer requested revision, the authors incorporated the feedback, "
                "and the reviewer subsequently confirmed the revised rule"
                if item["rule_id"] in EXPERT_REVIEW_REVISED_RULES
                else "source-located and accepted in the single-reviewer assessment"
            ),
        })
    return {
        "schema_version": "2.0",
        "scope": "Hydration and conservative electrolyte guidance for athlete decision support, with age-specific applicability safeguards",
        "source_registry": SOURCES,
        "rule_index": entries,
    }


def build_markdown(index) -> str:
    lines = [
        "# Hydration and Electrolyte Rule Base",
        "",
        "This rule base supports research evaluation and decision support. Clinical deployment requires independent expert review. Exact personalized quantities are calculated only from directly provided or measured inputs.",
        "",
        "| Rule ID | Layer | General principle | Applicability | Executable trigger | Executable action | Primary source |",
        "|---|---|---|---|---|---|---|",
    ]
    index_by_id = {item["rule_id"]: item for item in index["rule_index"]}
    for item in RULES:
        source_ids = ", ".join(
            link["source_id"]
            for link in index_by_id[item["rule_id"]]["executable_rule_evidence_links"]
        )
        trigger = item["condition_raw"].replace("|", "\\|")
        action = item["action_raw"].replace("|", "\\|")
        general = item["general_statement"].replace("|", "\\|")
        scope = item["applicability"]["scope_note"].replace("|", "\\|")
        lines.append(f"| {item['rule_id']} | {item['layer']} | {general} | {scope} | {trigger} | {action} | {source_ids} |")
    lines.extend([
        "",
        "## ACSM 2007 Table 4 evidence grid used by HYE-034",
        "",
        "These are approximate predicted sweat rates rather than participant-level observations. Exact grid values come from ACSM Table 4. A bounded between-grid interpolation within 50-90 kg, 18-28 degrees C dry-bulb temperature, and 8.5-15 km/h running is an author-defined exploratory calculation that ACSM neither proposed nor validated. Individual variance was not reported, and a condition-matched personal measurement has priority.",
        "",
        "| Body mass (kg) | Temperature (degrees C) | Running speed (km/h) | Predicted sweat rate (L/h) |",
        "|---:|---:|---:|---:|",
    ])
    with TABLE4_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            lines.append(
                f"| {row['body_mass_kg']} | {row['ambient_temperature_c']} | "
                f"{row['running_speed_kmh']} | {row['predicted_sweat_rate_l_h']} |"
            )
    lines.extend([
        "",
        "## Audit path",
        "",
        "Use `hydration_electrolyte_rule_index.json` to trace each general principle to review evidence and each executable trigger/action to its source file or authoritative record, source location, evidence summary, source type, study population, and applicability metadata.",
        "",
        "## Evidence boundary",
        "",
        "Rules derived from adult athlete studies carry an explicit adolescent-extrapolation note. The system requests missing measurements before calculating exact sweat rate, fluid volume, or sodium loss. Suspected exercise-associated hyponatremia routes to clinical assessment and does not produce self-treatment dosing.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    validate()
    index = build_index()
    rules_json = json.dumps(RULES, ensure_ascii=False, indent=2) + "\n"
    RULES_PATH.write_text(rules_json, encoding="utf-8")
    ACTIVE_RULES_PATH.write_text(rules_json, encoding="utf-8")
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    MARKDOWN_PATH.write_text(build_markdown(index), encoding="utf-8")
    print(f"Wrote {len(RULES)} rules to {RULES_PATH}")
    print(f"Synchronized active rules to {ACTIVE_RULES_PATH}")
    print(f"Wrote {len(index['rule_index'])} audit entries to {INDEX_PATH}")
    print(f"Wrote review table to {MARKDOWN_PATH}")


if __name__ == "__main__":
    main()
