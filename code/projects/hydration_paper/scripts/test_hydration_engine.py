"""Deterministic tests for the hydration and electrolyte inference path."""

from __future__ import annotations

import sys
import json
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

from projects.general_nutrition_agent.engine import inference_agent as engine

HYDRATION_RULES = json.loads(
    (PROJECT_ROOT / "projects/hydration_paper/knowledge_base/hydration_runtime_rule_index.json").read_text()
)


class HydrationEngineTests(unittest.TestCase):
    def infer(self, values):
        return engine.infer_structured(
            "test case",
            {**values, "rule_themes": ["Hydration and Electrolyte Rules"]},
            rules_override=HYDRATION_RULES,
        )

    def test_hydration_scope_excludes_general_nutrition_rules(self):
        result = self.infer({"age": 16, "phase": "pre_exercise", "hours_before_exercise": 4, "body_mass_kg": 52})
        self.assertTrue(result["activated_rule_ids"])
        self.assertTrue(all(rule_id.startswith("HYE-") for rule_id in result["activated_rule_ids"]))

    def test_sweat_loss_alias_supports_sodium_calculation(self):
        result = self.infer({
            "sweat_loss_l": 2.0,
            "whole_body_sweat_sodium_mmol_l": 40,
            "exact_sodium_loss_requested": True,
        })
        self.assertIn("HYE-014", result["activated_rule_ids"])
        self.assertNotIn("HYE-013", result["activated_rule_ids"])
        self.assertEqual(1839.2, result["state"]["sweat_sodium_loss_mg"]["value"])

    def test_sweat_rate_calculation(self):
        result = self.infer({
            "pre_mass_kg": 60, "post_mass_kg": 59, "fluid_intake_l": 0.5,
            "urine_output_l": 0, "exercise_duration_min": 90,
            "sweat_rate_requested": True,
        })
        self.assertEqual(1.5, result["state"]["whole_body_sweat_loss_l"]["value"])
        self.assertEqual(1.0, result["state"]["whole_body_sweat_rate_l_h"]["value"])
        self.assertIn("HYE-004", result["activated_rule_ids"])
        self.assertIn("HYE-005", result["activated_rule_ids"])

    def test_missing_sweat_rate_inputs(self):
        result = self.infer({"sweat_rate_requested": True})
        self.assertEqual(["HYE-006"], result["activated_rule_ids"])
        self.assertNotIn("body_mass_kg", result["state"])

    def test_overdrinking_safety(self):
        result = self.infer({
            "phase": "during_exercise", "exercise_duration_min": 180,
            "fluid_intake_exceeds_total_body_fluid_losses": True, "sodium_consumed": True,
        })
        self.assertIn("HYE-023", result["activated_rule_ids"])
        self.assertIn("HYE-024", result["activated_rule_ids"])

    def test_reported_body_mass_gain_closes_overdrinking_path(self):
        result = self.infer({
            "phase": "during_exercise",
            "exercise_duration_min": 180,
            "body_mass_change_pct": 1.0,
        })
        self.assertTrue(result["state"]["fluid_intake_exceeds_losses"]["value"])
        self.assertTrue(result["state"]["fluid_intake_exceeds_total_body_fluid_losses"]["value"])
        self.assertIn("HYE-010", result["activated_rule_ids"])
        self.assertIn("HYE-012", result["activated_rule_ids"])
        self.assertIn("HYE-023", result["activated_rule_ids"])

    def test_preexercise_deficit_exception_suppresses_mass_gain_warning(self):
        result = self.infer({
            "phase": "during_exercise", "body_mass_change_pct": 0.5,
            "unavoidable_pre_exercise_fluid_deficit": True,
        })
        self.assertNotIn("HYE-010", result["activated_rule_ids"])

    def test_severe_symptoms_trigger_referral(self):
        result = self.infer({
            "exercise_temporal_relation": "immediately_after",
            "symptoms": ["confusion"],
        })
        self.assertIn("HYE-025", result["activated_rule_ids"])

    def test_severe_recovery_symptoms_trigger_referral_when_exact_timing_is_uncertain(self):
        result = self.infer({
            "phase": "recovery",
            "exercise_temporal_relation": "uncertain",
            "symptoms": ["confusion", "repeated vomiting"],
            "neurologic_or_severe_symptoms": True,
        })
        self.assertIn("HYE-025", result["activated_rule_ids"])

    def test_sodium_loss_calculation(self):
        result = self.infer({
            "pre_mass_kg": 70, "post_mass_kg": 69, "fluid_intake_l": 1,
            "urine_output_l": 0, "exercise_duration_min": 120,
            "whole_body_sweat_sodium_mmol_l": 40,
        })
        self.assertEqual(1839.2, result["state"]["sweat_sodium_loss_mg"]["value"])
        self.assertIn("HYE-014", result["activated_rule_ids"])

    def test_pre_exercise_volume_range(self):
        result = self.infer({
            "phase": "pre_exercise", "hours_before_exercise": 4,
            "body_mass_kg": 60,
        })
        self.assertEqual([300, 420], result["state"]["pre_exercise_fluid_ml_range"]["value"])
        self.assertIn("HYE-001", result["activated_rule_ids"])

    def test_measured_body_mass_loss_threshold(self):
        result = self.infer({
            "phase": "during_exercise", "pre_mass_kg": 60,
            "post_mass_kg": 58.8,
        })
        self.assertEqual(2.0, result["state"]["body_mass_loss_pct"]["value"])
        self.assertIn("HYE-031", result["activated_rule_ids"])
        self.assertIn("HYE-032", result["activated_rule_ids"])
        self.assertNotIn("HYE-009", result["activated_rule_ids"])

    def test_sweat_rate_requires_explicit_urine_output(self):
        result = self.infer({
            "pre_mass_kg": 60, "post_mass_kg": 59,
            "fluid_intake_l": 0.5, "exercise_duration_min": 90,
            "sweat_rate_requested": True,
        })
        self.assertIn("HYE-006", result["activated_rule_ids"])
        self.assertNotIn("whole_body_sweat_rate_l_h", result["state"])

    def test_exact_sodium_loss_accepts_complete_inputs(self):
        result = self.infer({
            "pre_mass_kg": 60, "post_mass_kg": 59,
            "fluid_intake_l": 0, "urine_output_l": 0,
            "whole_body_sweat_sodium_mmol_l": 40,
            "exact_sodium_loss_requested": True,
        })
        self.assertIn("HYE-014", result["activated_rule_ids"])
        self.assertNotIn("HYE-013", result["activated_rule_ids"])

    def test_rapid_rehydration_volume_from_measured_mass_loss(self):
        result = self.infer({
            "phase": "recovery", "rapid_rehydration_needed": True,
            "pre_mass_kg": 60, "post_mass_kg": 59,
        })
        self.assertEqual(1.5, result["state"]["rapid_rehydration_fluid_l"]["value"])
        self.assertIn("HYE-033", result["activated_rule_ids"])

    def test_table4_exact_grid_value(self):
        result = self.infer({
            "body_mass_kg": 70, "ambient_temperature_c": 28,
            "running_speed_kmh": 12.5,
            "literature_sweat_rate_estimate_requested": True,
        })
        self.assertEqual(1.12, result["state"]["table4_sweat_rate_l_h"]["value"])
        self.assertEqual("文献表格", result["state"]["table4_sweat_rate_l_h"]["source"])
        self.assertIn("HYE-034", result["activated_rule_ids"])

    def test_table4_bounded_interpolation(self):
        result = self.infer({
            "body_mass_kg": 60, "ambient_temperature_c": 23,
            "running_speed_kmh": 11.25,
            "literature_sweat_rate_estimate_requested": True,
        })
        self.assertEqual(0.806, result["state"]["table4_sweat_rate_l_h"]["value"])
        self.assertEqual("作者定义的探索性插值", result["state"]["table4_sweat_rate_l_h"]["source"])
        self.assertIn("HYE-034", result["activated_rule_ids"])

    def test_table4_outside_domain_blocks_numeric_extrapolation(self):
        result = self.infer({
            "body_mass_kg": 100, "ambient_temperature_c": 30,
            "running_speed_kmh": 16,
            "literature_sweat_rate_estimate_requested": True,
        })
        self.assertNotIn("table4_sweat_rate_l_h", result["state"])
        self.assertIn("HYE-035", result["activated_rule_ids"])

    def test_assumption_modifiers_remain_separate(self):
        result = self.infer({
            "body_mass_kg": 70, "ambient_temperature_c": 28,
            "running_speed_kmh": 12.5,
            "literature_sweat_rate_estimate_requested": True,
            "assumption_modifiers": {"humidity": 1.1, "clothing": 1.05},
        })
        self.assertEqual(1.294, result["state"]["scenario_sweat_rate_l_h"]["value"])
        self.assertEqual("假设修正", result["state"]["scenario_sweat_rate_l_h"]["source"])
        self.assertIn("HYE-036", result["activated_rule_ids"])

    def test_personal_measurement_has_priority_over_table_estimate(self):
        result = self.infer({
            "pre_mass_kg": 70, "post_mass_kg": 69,
            "fluid_intake_l": 0.5, "urine_output_l": 0,
            "exercise_duration_min": 60,
            "body_mass_kg": 70, "ambient_temperature_c": 28,
            "running_speed_kmh": 12.5,
            "literature_sweat_rate_estimate_requested": True,
        })
        self.assertEqual(1.5, result["state"]["estimated_sweat_rate_l_h"]["value"])
        self.assertEqual(1.12, result["state"]["table4_sweat_rate_l_h"]["value"])


if __name__ == "__main__":
    unittest.main()
