#!/usr/bin/env python3
"""Verify that every hydration rule has an executable end-to-end witness case."""

from __future__ import annotations

import sys
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from projects.general_nutrition_agent.engine import inference_agent as engine


WITNESSES = {
    "HYE-001": {"phase": "pre_exercise", "hours_before_exercise": 4, "body_mass_kg": 60},
    "HYE-002": {"phase": "pre_exercise", "initial_pre_exercise_hydration_completed": True, "hours_before_exercise": 2, "body_mass_kg": 60, "urine_concentrated": True},
    "HYE-003": {"phase": "pre_exercise", "exact_fluid_target_requested": True},
    "HYE-004": {"pre_mass_kg": 60, "post_mass_kg": 59, "fluid_intake_l": 0.5, "urine_output_l": 0},
    "HYE-005": {"pre_mass_kg": 60, "post_mass_kg": 59, "fluid_intake_l": 0.5, "urine_output_l": 0, "exercise_duration_min": 90},
    "HYE-006": {"sweat_rate_requested": True},
    "HYE-007": {"sweat_test_count": 1, "target_conditions_match_test": False},
    "HYE-008": {"personalized_plan_requested": True, "sweat_test_count": 1},
    "HYE-010": {"phase": "during_exercise", "pre_mass_kg": 60, "post_mass_kg": 60.5},
    "HYE-011": {"phase": "during_exercise", "universal_fixed_rate_proposed": True},
    "HYE-012": {"phase": "during_exercise", "planned_fluid_rate_l_h": 1.0, "estimated_total_body_fluid_loss_rate_l_h": 0.7},
    "HYE-013": {"exact_sodium_loss_requested": True},
    "HYE-014": {"pre_mass_kg": 60, "post_mass_kg": 59, "fluid_intake_l": 0, "urine_output_l": 0, "whole_body_sweat_sodium_mmol_l": 40},
    "HYE-015": {"local_sweat_sodium_mmol_l": 50, "validated_whole_body_conversion": False},
    "HYE-016": {"sweat_test_setting": "field", "fluid_intake_l": "missing", "urine_output_l": "missing"},
    "HYE-017": {"repeat_sweat_sodium_change_pct": 10, "conditions_changed": False},
    "HYE-018": {"exercise_duration_min": 90, "environment": "hot"},
    "HYE-019": {"exercise_duration_min": 40, "intensity": "low", "environment": "normal", "sweat_loss_category": "low"},
    "HYE-020": {"phase": "recovery", "pre_mass_kg": 60, "post_mass_kg": 59},
    "HYE-021": {"phase": "recovery", "rapid_rehydration_needed": True, "pre_mass_kg": 60, "post_mass_kg": 59},
    "HYE-022": {"universal_optimal_beverage_claim": True},
    "HYE-023": {"fluid_intake_exceeds_total_body_fluid_losses": True},
    "HYE-024": {"fluid_intake_exceeds_total_body_fluid_losses": True, "sodium_consumed": True},
    "HYE-025": {"exercise_temporal_relation": "immediately_after", "symptoms": ["confusion"]},
    "HYE-026": {"EAH_suspected": True},
    "HYE-027": {"exercise_temporal_relation": "immediately_after", "serum_sodium_mmol_l": 134},
    "HYE-028": {"age": 16, "phase": "recovery", "rapid_rehydration_needed": True, "pre_mass_kg": 60, "post_mass_kg": 59},
    "HYE-029": {"age": 11, "adult_sweat_rate_assumed": True},
    "HYE-030": {"environment": "hot", "pre_mass_kg": 60, "post_mass_kg": 58.8},
    "HYE-031": {"pre_mass_kg": 60, "post_mass_kg": 59},
    "HYE-032": {"phase": "during_exercise", "pre_mass_kg": 60, "post_mass_kg": 58.8},
    "HYE-033": {"phase": "recovery", "rapid_rehydration_needed": True, "pre_mass_kg": 60, "post_mass_kg": 59},
    "HYE-034": {"body_mass_kg": 70, "ambient_temperature_c": 23, "running_speed_kmh": 12.5, "literature_sweat_rate_estimate_requested": True},
    "HYE-035": {"body_mass_kg": 100, "ambient_temperature_c": 30, "running_speed_kmh": 16, "literature_sweat_rate_estimate_requested": True},
    "HYE-036": {"body_mass_kg": 70, "ambient_temperature_c": 28, "running_speed_kmh": 12.5, "literature_sweat_rate_estimate_requested": True, "assumption_modifiers": {"humidity": 1.1}},
}


def main() -> None:
    hydration_rules_path = PROJECT_ROOT / "projects/hydration_paper/knowledge_base/hydration_electrolyte_rules.json"
    hydration_rules = json.loads(hydration_rules_path.read_text(encoding="utf-8"))
    rule_ids = {rule["rule_id"] for rule in hydration_rules}
    witness_ids = set(WITNESSES)
    if rule_ids != witness_ids:
        raise AssertionError(
            f"Rule/witness mismatch: missing witnesses={sorted(rule_ids - witness_ids)}, "
            f"orphan witnesses={sorted(witness_ids - rule_ids)}"
        )

    failures = []
    for rule_id, values in WITNESSES.items():
        result = engine.infer_structured(
            f"Closure witness for {rule_id}",
            {**values, "rule_themes": ["Hydration and Electrolyte Rules"]},
        )
        if rule_id not in result["activated_rule_ids"]:
            failures.append(f"{rule_id}: trigger is unreachable from its witness inputs")
            continue
        rule = next(item for item in hydration_rules if item["rule_id"] == rule_id)
        for action in rule["actions"]:
            if action.get("kind") == "formula" and action.get("target") not in result["state"]:
                failures.append(
                    f"{rule_id}: formula target {action.get('target')} was not produced"
                )

    if failures:
        raise AssertionError("\n".join(failures))
    print(f"PASS: all {len(rule_ids)} rules have an executable closure witness.")


if __name__ == "__main__":
    main()
