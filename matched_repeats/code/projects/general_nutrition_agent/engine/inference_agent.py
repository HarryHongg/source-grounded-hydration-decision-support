"""
通用推理 Agent
- 接受自然语言问题
- LLM 解析变量 → 检索规则 → 代入计算 → 风险评估 → LLM 整理回答
- 规则从 rule_index.json 加载，不在代码中硬编码
"""

import json, os, re, sys
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Optional
from enum import Enum
from openai import OpenAI
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from projects.hydration_paper.scripts.sweat_rate_table4 import estimate_table4_sweat_rate

# ============================================================
# 配置
# ============================================================

# 优先从 config.json 读取，其次从环境变量，最后用默认值
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
_config = {}
if os.path.exists(CONFIG_PATH):
    with open(CONFIG_PATH) as f:
        _config = json.load(f)

LLM_CLIENT = OpenAI(
    base_url=_config.get("openai_base_url", os.getenv("OPENAI_BASE_URL", "http://localhost:8000/v1")),
    api_key=_config.get("openai_api_key", os.getenv("OPENAI_API_KEY", "not-needed")),
)
LLM_MODEL = _config.get("model", os.getenv("LLM_MODEL", "gpt-4o-mini"))

RULES_PATH = os.path.join(os.path.dirname(__file__), "rule_index.json")
with open(RULES_PATH) as f:
    ALL_RULES = json.load(f)


def _validate_structured_actions(rules: list[dict]) -> None:
    """Fail fast if the compiled rule index does not contain usable actions."""
    valid_kinds = {"constraint", "advisory", "formula", "requirement"}
    valid_effects = {"BLOCK", "WARN", "INFO", "ALLOW"}
    for rule in rules:
        if str(rule.get("schema_version", "")).startswith("2."):
            if not rule.get("layer") or not rule.get("general_statement"):
                raise ValueError(f"Rule {rule.get('rule_id')} lacks schema 2.0 general metadata")
            if not isinstance(rule.get("applicability"), dict):
                raise ValueError(f"Rule {rule.get('rule_id')} lacks applicability metadata")
        actions = rule.get("actions")
        if not isinstance(actions, list) or not actions:
            raise ValueError(f"规则 {rule.get('rule_id')} 缺少结构化 actions")
        for action in actions:
            if action.get("kind") not in valid_kinds:
                raise ValueError(
                    f"规则 {rule.get('rule_id')} 的 action kind 无效: {action.get('kind')}"
                )
            effect = action.get("effect")
            if effect is not None and effect not in valid_effects:
                raise ValueError(
                    f"规则 {rule.get('rule_id')} 的 action effect 无效: {effect}"
                )


_validate_structured_actions(ALL_RULES)

# ============================================================
# 核心数据结构
# ============================================================

class VarSource(Enum):
    MEASURED = "实测"
    COMPUTED = "计算"
    LITERATURE_TABLE = "文献表格"
    LITERATURE_INTERPOLATED = "作者定义的探索性插值"
    ASSUMPTION_ADJUSTED = "假设修正"
    INFERRED_STAGE = "推断-阶段"
    INFERRED_EQ = "推断-方程"
    INFERRED_POP = "推断-人群"
    INFERRED_CONSERVATIVE = "推断-保守"
    UNKNOWN = "未知"

@dataclass
class Variable:
    name: str
    value: Optional[Any] = None
    source: VarSource = VarSource.UNKNOWN
    unit: str = ""

# ============================================================
# 参考人群数据
# ============================================================

POPULATION_REF = {
    ("U12/13", "male"):   {"weight_kg": (44.6, 7.0), "height_cm": (154.4, 4.3), "ffm_kg": (31.1, 3.5), "rmr_kcal": (1892, 211)},
    ("U15", "male"):      {"weight_kg": (70.3, 6.7), "height_cm": (184.5, 5.3), "ffm_kg": (42.9, 5.8), "rmr_kcal": (2023, 162)},
    ("U18", "male"):      {"weight_kg": (70.3, 6.7), "height_cm": (184.5, 5.3), "ffm_kg": (57.2, 6.1), "rmr_kcal": (2236, 93)},
    ("U21", "male"):      {"weight_kg": (76.6, 7.1), "height_cm": (186.1, 7.2), "ffm_kg": (62.0, 7.0), "rmr_kcal": (2300, 100)},
    ("U15", "female"):    {"weight_kg": (58.0, 8.0), "height_cm": (165.0, 7.0), "ffm_kg": (38.0, 5.0), "rmr_kcal": (1700, 150)},
    ("U18", "female"):    {"weight_kg": (62.0, 8.0), "height_cm": (168.0, 6.0), "ffm_kg": (43.0, 5.0), "rmr_kcal": (1850, 150)},
}

def get_age_group(age: float) -> str:
    if age <= 13: return "U12/13"
    if age <= 15: return "U15"
    if age <= 18: return "U18"
    return "U21"

def infer_growth_phase(age: float) -> str:
    if age <= 11: return "pre_PHV"
    if age <= 14: return "around_PHV"
    if age <= 19: return "post_PHV"
    return "young_adult"

# ============================================================
# 阶段 0: LLM 解析 NL 输入 → 结构化变量
# ============================================================

EXTRACTION_PROMPT = """Extract hydration- and electrolyte-related structured variables from the user's natural-language question.

User question:
{question}

Return a single JSON object and no other text.

Use these standard variable names when the information is directly present:
- Athlete: age, sex(male/female), sport, user_type(child_or_prepubescent/adolescent_athlete/adult_athlete), body_mass_kg.
- Exercise: phase(pre_exercise/during_exercise/recovery), context(training/competition), exercise_duration_min, hours_before_exercise, intensity(low/moderate/high), environment(hot/warm/normal/cold), ambient_temperature_c, running_speed_kmh, rapid_rehydration_needed.
- Mass balance: pre_mass_kg, post_mass_kg, fluid_intake_l, urine_output_l, whole_body_sweat_loss_l, body_mass_change_pct, body_mass_loss_pct, sweat_test_count, sweat_test_setting(field/laboratory), target_conditions_match_test.
- Fluid plan: planned_fluid_rate_l_h, estimated_sweat_rate_l_h, estimated_total_body_fluid_loss_rate_l_h, fluid_intake_exceeds_losses, fluid_intake_exceeds_total_body_fluid_losses, unavoidable_pre_exercise_fluid_deficit, universal_fixed_rate_proposed, sodium_consumed, beverage_type(water/sports_drink/oral_rehydration_solution/energy_drink/other), carbohydrate_delivery_needed.
- Pre-exercise follow-up: initial_pre_exercise_hydration_completed. Set it only when the earlier pre-exercise hydration step is explicitly reported as completed.
- Sweat sodium: local_sweat_sodium_mmol_l, whole_body_sweat_sodium_mmol_l, validated_whole_body_conversion, exact_sodium_loss_requested, repeat_sweat_sodium_change_pct, conditions_changed.
- Hydration observations: urine_absent, urine_concentrated, sweat_loss_category(low/moderate/high), meaningful_sweat_loss, exercise_induced_dehydration.
- Safety: symptoms, exercise_temporal_relation(during/immediately_after/within_24h/unrelated), EAH_suspected, serum_sodium_mmol_l, neurologic_or_severe_symptoms.
- Request flags: sweat_rate_requested, literature_sweat_rate_estimate_requested, personalized_plan_requested, exact_fluid_target_requested, universal_optimal_beverage_claim, adult_sweat_rate_assumed.
- Exploratory sensitivity analysis: assumption_modifiers. Extract this object only when the user explicitly supplies named numeric multipliers; never create multiplier values.

Extraction rules:
1. Extract only variables that are directly stated in the user question or can be deterministically computed from directly stated values.
2. Do not guess age, sex, body mass, sweat rate, sweat sodium, fluid intake, urine output, symptoms, environment, or diagnosis.
3. Do not output variables with null values. Omit unavailable variables.
4. If the user explicitly says a relevant value is unavailable, unmeasured, or withheld, output that variable with the string "missing". Do not create broad missing nutrient fields unless the user explicitly names those variables.
5. If the user gives ambiguous information that cannot be normalized safely, output that variable with the string "uncertain" and include a short "<variable>_note" field explaining the ambiguity.
6. Prefer extracting raw measurements. The deterministic engine will compute body-mass change, sweat loss, sweat rate, and sodium loss. If the input directly supplies a computed value, include it and add "<variable>_source": "computed".
7. Preserve numeric values as numbers, not strings. Convert common units when the conversion is unambiguous.
8. Use English values and snake_case values where practical, for example "pre_training", "adolescent_athlete", "protein_powder".
9. Do not infer EAH or another diagnosis. Extract reported symptoms as an array. Set neurologic_or_severe_symptoms only when severe headache, repeated vomiting, confusion, altered mental status, seizure, respiratory distress, or reduced consciousness is directly reported.
10. Set request flags from the user's explicit request, even when the requested calculation inputs are absent. For example, a request to calculate sweat rate sets sweat_rate_requested=true.
11. Use arrays for multiple symptoms. Preserve explicit negative statements as false or zero when relevant, such as "did not urinate" -> urine_output_l=0 and urine_absent=true.
12. Convert mL to L and minutes to numeric minutes only when unambiguous. Keep pre- and post-exercise mass distinct from general body mass.
13. Set literature_sweat_rate_estimate_requested=true only when the user asks for a literature-table estimate from body mass, ambient temperature, and running speed. This estimate is distinct from a measured personal sweat-rate calculation.
14. Preserve explicitly supplied assumption_modifiers as an object of positive numeric multipliers. Do not infer modifiers for humidity, clothing, acclimatization, fitness, sex, or any other factor.

Also output:
- rule_themes: ["Hydration and Electrolyte Rules"] when the question concerns hydration, sweat, sodium, beverages, heat, dehydration, or EAH.
- question_type: one of "calculation", "risk_assessment", "hydration_advice", "recovery_advice", or "general".

Output format:
{{
  "age": 16,
  "sport": "soccer",
  "phase": "recovery",
  "pre_mass_kg": 60.0,
  "post_mass_kg": 59.0,
  "fluid_intake_l": 0.5,
  "urine_output_l": 0.0,
  "exercise_duration_min": 90,
  "sweat_rate_requested": true,
  "rule_themes": ["Hydration and Electrolyte Rules"],
  "question_type": "calculation"
}}"""


def _loads_json_object(raw: str) -> dict:
    """Parse a JSON object from an LLM response."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        parsed = json.loads(match.group(0))
        if isinstance(parsed, dict):
            return parsed

    preview = text[:500].replace("\n", "\\n")
    raise ValueError(f"LLM parser did not return a valid JSON object. Preview: {preview}")


def extract_state_from_nl(question: str) -> dict:
    """LLM 将自然语言问题解析为结构化状态"""
    resp = LLM_CLIENT.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": EXTRACTION_PROMPT.format(question=question)}],
        temperature=0.1,
    )
    raw = resp.choices[0].message.content or ""
    return _loads_json_object(raw)


# ============================================================
# 阶段 1: 规则检索
# ============================================================

def retrieve_rules(state_vars: dict, theme_hints: list[str], question: str, max_rules: int = 20) -> list[dict]:
    """根据变量、主题提示和问题关键词检索相关规则"""
    if ALL_RULES and all(rule.get("rule_id", "").startswith("HYE-") for rule in ALL_RULES):
        return ALL_RULES[:]
    scored = []
    question_lower = question.lower()

    for rule in ALL_RULES:
        score = 0.0

        # 主题匹配
        if rule["theme"] in theme_hints:
            score += 3.0

        # 变量匹配: 规则需要的变量中有多少在 state 中出现
        rule_vars = set(rule.get("vars", []))
        state_keys = set(state_vars.keys())
        if rule_vars:
            score += len(rule_vars & state_keys) / len(rule_vars) * 2.0

        # 关键词匹配
        keywords = {
            "蛋白质": ["蛋白", "protein", "氨基酸", "肌肉"],
            "碳水": ["碳水", "糖", "主食", "米饭", "面", " glycogen"],
            "脂肪": ["脂肪", "油", "fat", "omega"],
            "能量": ["能量", "卡路里", "热量", "kcal", "消耗", "摄入"],
            "水分": ["水", "补水", "脱水", "hydration", "喝水", "饮料"],
            "微量元素": ["钙", "铁", "维生素", "钙片", "贫血", "缺"],
            "补充剂": ["补剂", "肌酸", "咖啡因", "蛋白粉", "supplement"],
            "进食时机": ["什么时候吃", "训练前", "训练后", "赛前", "恢复", "早餐"],
            "REDS": ["red", "能量可用", "月经", "闭经", "骨密度"],
            "食物选择": ["吃什么", "食物", "蔬菜", "水果", "肉", "面包", "鱼", "坚果"],
            "青少年": ["青少年", "儿童", "小孩", "发育", "生长"],
        }
        for theme, kws in keywords.items():
            for kw in kws:
                if kw.lower() in question_lower:
                    if theme in rule["theme"]:
                        score += 0.5
                        break

        if score > 0:
            scored.append((score, rule))

    scored.sort(key=lambda x: -x[0])
    return [r for _, r in scored[:max_rules]]


# ============================================================
# 阶段 2: 状态构建（变量映射 + 缺失填补）
# ============================================================

def build_state(raw_vars: dict) -> dict[str, Variable]:
    """Build hydration state using direct measurements and deterministic calculations."""
    state: dict[str, Variable] = {}
    source_markers = {
        key[:-7]: value for key, value in raw_vars.items() if key.endswith("_source")
    }
    for key, val in raw_vars.items():
        if key in {"rule_themes", "question_type"} or key.endswith(("_source", "_note")):
            continue
        if val is None or val == "":
            continue
        if isinstance(val, str):
            val = val.strip().lower().replace(" ", "_")
        source = VarSource.COMPUTED if source_markers.get(key) == "computed" else VarSource.MEASURED
        state[key] = Variable(key, val, source, "")

    def number(name: str) -> Optional[float]:
        if name not in state or isinstance(state[name].value, bool):
            return None
        try:
            return float(state[name].value)
        except (TypeError, ValueError):
            return None

    def put(name: str, value: Any, unit: str = "") -> None:
        if name not in state and value is not None:
            state[name] = Variable(name, value, VarSource.COMPUTED, unit)

    def put_with_source(name: str, value: Any, source: VarSource, unit: str = "") -> None:
        if name not in state and value is not None:
            state[name] = Variable(name, value, source, unit)

    # Normalize legacy parser names without guessing values.
    aliases = {
        "pre_exercise_weight_kg": "pre_mass_kg",
        "post_exercise_weight_kg": "post_mass_kg",
        "weight_kg": "body_mass_kg",
        "body_weight_loss_pct": "body_mass_loss_pct",
        "sweat_loss_l": "whole_body_sweat_loss_l",
    }
    for old, new in aliases.items():
        if old in state and new not in state:
            state[new] = Variable(new, state[old].value, state[old].source, state[old].unit)

    age = number("age")
    if age is not None and "user_type" not in state:
        if age < 13:
            put("user_type", "child_or_prepubescent")
        elif age <= 19:
            put("user_type", "adolescent_athlete")
        else:
            put("user_type", "adult_athlete")

    body_mass = number("body_mass_kg")
    hours_before = number("hours_before_exercise")
    phase_value = state.get("phase", Variable("phase", None)).value
    if phase_value == "pre_exercise" and body_mass is not None and hours_before is not None:
        if hours_before >= 4:
            put("pre_exercise_fluid_ml_range", [round(body_mass * 5), round(body_mass * 7)], "mL")
        urine_absent = state.get("urine_absent", Variable("urine_absent", False)).value is True
        urine_concentrated = state.get("urine_concentrated", Variable("urine_concentrated", False)).value is True
        if 1.5 <= hours_before <= 2.5 and (urine_absent or urine_concentrated):
            put("additional_pre_exercise_fluid_ml_range", [round(body_mass * 3), round(body_mass * 5)], "mL")

    duration_min = number("exercise_duration_min")
    if duration_min is not None and duration_min > 0:
        put("duration_h", round(duration_min / 60.0, 4), "h")
        put("prolonged_exercise", duration_min >= 60)

    pre_mass = number("pre_mass_kg")
    post_mass = number("post_mass_kg")
    if pre_mass is not None and post_mass is not None and pre_mass > 0:
        mass_change_pct = (post_mass - pre_mass) / pre_mass * 100
        put("body_mass_change_pct", round(mass_change_pct, 3), "%")
        put("body_mass_loss_pct", round(max(0.0, -mass_change_pct), 3), "%")
        put("body_mass_loss_kg", round(max(0.0, pre_mass - post_mass), 3), "kg")
        put("exercise_induced_dehydration", post_mass < pre_mass)
        put("meaningful_sweat_loss", post_mass < pre_mass)

        rapid_rehydration_needed = state.get(
            "rapid_rehydration_needed", Variable("rapid_rehydration_needed", False)
        ).value is True
        if phase_value == "recovery" and rapid_rehydration_needed and post_mass < pre_mass:
            put("rapid_rehydration_fluid_l", round((pre_mass - post_mass) * 1.5, 3), "L")

    fluid_intake = number("fluid_intake_l")
    urine_output = number("urine_output_l")
    duration_h = number("duration_h")
    if pre_mass is not None and post_mass is not None and fluid_intake is not None and urine_output is not None:
        sweat_loss = pre_mass - post_mass + fluid_intake - urine_output
        if sweat_loss >= 0:
            put("whole_body_sweat_loss_l", round(sweat_loss, 3), "L")
            if duration_h is not None and duration_h > 0:
                put("whole_body_sweat_rate_l_h", round(sweat_loss / duration_h, 3), "L/h")
                put("estimated_sweat_rate_l_h", round(sweat_loss / duration_h, 3), "L/h")

    literature_estimate_requested = state.get(
        "literature_sweat_rate_estimate_requested",
        Variable("literature_sweat_rate_estimate_requested", False),
    ).value is True
    table_mass = number("body_mass_kg")
    table_temperature = number("ambient_temperature_c")
    table_speed = number("running_speed_kmh")
    if literature_estimate_requested and None not in (table_mass, table_temperature, table_speed):
        table_result = estimate_table4_sweat_rate(table_mass, table_temperature, table_speed)
        put("table4_source_domain", table_result["domain"])
        put("table4_estimate_status", table_result["status"])
        put("table4_estimate_available", table_result["available"])
        if table_result["available"]:
            provenance = (
                VarSource.LITERATURE_TABLE
                if table_result["status"] == "literature_table_value"
                else VarSource.LITERATURE_INTERPOLATED
            )
            put_with_source(
                "table4_sweat_rate_l_h", table_result["sweat_rate_l_h"], provenance, "L/h"
            )
            put("table4_source", table_result["source"])
            put("table4_uncertainty", table_result["uncertainty"])
            # A personal mass-balance estimate remains the operational priority.
            if "estimated_sweat_rate_l_h" not in state:
                put_with_source(
                    "estimated_sweat_rate_l_h", table_result["sweat_rate_l_h"], provenance, "L/h"
                )

            modifiers = state.get("assumption_modifiers")
            if modifiers and isinstance(modifiers.value, dict):
                numeric_modifiers = {
                    str(name): float(value)
                    for name, value in modifiers.value.items()
                    if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
                }
                if numeric_modifiers:
                    multiplier = 1.0
                    for value in numeric_modifiers.values():
                        multiplier *= value
                    put_with_source(
                        "scenario_sweat_rate_l_h",
                        round(table_result["sweat_rate_l_h"] * multiplier, 3),
                        VarSource.ASSUMPTION_ADJUSTED,
                        "L/h",
                    )
                    put("assumption_multiplier_product", round(multiplier, 4))
                    put("assumption_scenario_only", True)

    planned_rate = number("planned_fluid_rate_l_h")
    estimated_rate = number("estimated_sweat_rate_l_h")
    if planned_rate is not None and estimated_rate is not None:
        put("fluid_intake_exceeds_losses", planned_rate > estimated_rate)
    estimated_total_loss_rate = number("estimated_total_body_fluid_loss_rate_l_h")
    if planned_rate is not None and estimated_total_loss_rate is not None:
        put(
            "fluid_intake_exceeds_total_body_fluid_losses",
            planned_rate > estimated_total_loss_rate,
        )
    reported_mass_change_pct = number("body_mass_change_pct")
    if phase_value == "during_exercise" and reported_mass_change_pct is not None and reported_mass_change_pct > 0:
        put("fluid_intake_exceeds_losses", True)
        put("fluid_intake_exceeds_total_body_fluid_losses", True)
    if "unavoidable_pre_exercise_fluid_deficit" not in state:
        put("unavoidable_pre_exercise_fluid_deficit", False)

    if any(
        name in state
        for name in (
            "sweat_test_count", "sweat_test_setting", "local_sweat_sodium_mmol_l",
            "whole_body_sweat_sodium_mmol_l", "repeat_sweat_sodium_change_pct",
        )
    ):
        put("sweat_test_available", True)

    whole_sodium = number("whole_body_sweat_sodium_mmol_l")
    sweat_loss = number("whole_body_sweat_loss_l")
    if whole_sodium is not None and sweat_loss is not None:
        put("sweat_sodium_loss_mg", round(sweat_loss * whole_sodium * 22.99, 1), "mg")

    symptoms = state.get("symptoms")
    if symptoms and "neurologic_or_severe_symptoms" not in state:
        values = symptoms.value if isinstance(symptoms.value, list) else [symptoms.value]
        severe_terms = {
            "confusion", "altered_mental_status", "seizure", "severe_headache",
            "repeated_vomiting", "respiratory_distress", "reduced_consciousness",
            "unconsciousness",
        }
        put("neurologic_or_severe_symptoms", any(str(v).lower().replace(" ", "_") in severe_terms for v in values))

    # Explicit request flags activate missing-information safeguards without inventing measurements.
    if (
        state.get("sweat_rate_requested", Variable("x", False)).value is True
        and not literature_estimate_requested
    ):
        for required in (
            "pre_mass_kg", "post_mass_kg", "fluid_intake_l", "urine_output_l", "duration_h",
        ):
            if required not in state:
                state[required] = Variable(required, "missing", VarSource.UNKNOWN)
    if state.get("exact_sodium_loss_requested", Variable("x", False)).value is True:
        for required in ("whole_body_sweat_loss_l", "whole_body_sweat_sodium_mmol_l"):
            if required not in state:
                state[required] = Variable(required, "missing", VarSource.UNKNOWN)
    if state.get("exact_fluid_target_requested", Variable("x", False)).value is True and "body_mass_kg" not in state:
        state["body_mass_kg"] = Variable("body_mass_kg", "missing", VarSource.UNKNOWN)
    if state.get("EAH_suspected", Variable("x", False)).value is True and "serum_sodium_mmol_l" not in state:
        state["serum_sodium_mmol_l"] = Variable("serum_sodium_mmol_l", "missing", VarSource.UNKNOWN)

    return state


# ============================================================
# 阶段 3: 条件评估与规则匹配（使用结构化 conditions 字段）
# ============================================================

# 约束变量集合：规则中作为推荐目标的变量，用户不提供时从阈值生成推荐
def eval_single_condition(cond: dict, state: dict[str, Variable]) -> tuple[bool, bool]:
    """评估单个结构化条件。返回 (满足?, 是否来自推断)"""
    var = cond.get("var", "")
    op = cond.get("op", "eq")
    expected = cond.get("value")

    if var not in state:
        return False, False

    actual = state[var].value
    is_inferred = state[var].source not in (VarSource.MEASURED, VarSource.COMPUTED)

    try:
        if op == "available_number":
            return (
                isinstance(actual, (int, float)) and not isinstance(actual, bool),
                is_inferred,
            )
        if op == "unavailable":
            return actual in {"missing", "uncertain"}, is_inferred
        if op in ("eq", "="):   return actual == expected, is_inferred
        if op in ("neq", "!="): return actual != expected, is_inferred
        if op in ("lt", "<"):   return actual < expected, is_inferred
        if op in ("lte", "<="): return actual <= expected, is_inferred
        if op in ("gt", ">"):   return actual > expected, is_inferred
        if op in ("gte", ">="): return actual >= expected, is_inferred
        if op == "in":
            if isinstance(expected, list):
                return actual in expected, is_inferred
    except (TypeError, ValueError):
        return False, False
    return False, False


def match_rules(state: dict[str, Variable], rules: list[dict]) -> list[tuple[dict, float]]:
    """匹配规则。条件全部满足则激活。当条件中的变量属于约束变量且用户未提供时，
    不作为匹配失败，该约束阈值将在后续阶段转换为推荐输出。"""
    activated = []
    for rule in rules:
        conditions = rule.get("conditions", [])
        if not conditions:
            continue

        n_total = 0
        n_inferred = 0
        all_ok = True

        for cond in conditions:
            if "or_group" in cond:
                or_ok = False
                or_inferred = False
                for sub in cond["or_group"]:
                    s, inf = eval_single_condition(sub, state)
                    if s:
                        or_ok = True
                        or_inferred = inf
                        break
                if not or_ok:
                    all_ok = False
                    break
                n_total += 1
                if or_inferred:
                    n_inferred += 1
            else:
                s, inf = eval_single_condition(cond, state)
                if not s:
                    all_ok = False
                    break
                n_total += 1
                if inf:
                    n_inferred += 1

        if all_ok and n_total > 0:
            r_i = n_inferred / n_total
            activated.append((rule, r_i))

    return activated


# ============================================================
# 阶段 3b: 从激活规则的 action 中提取约束作为推荐目标
# ============================================================

def extract_recommendations(
    activated: list[tuple[dict, float]], state: dict[str, Variable],
) -> tuple[list[dict], float]:
    """Return executable formula results plus advisory and constraint outputs."""
    recs: list[dict] = []
    risk_by_rule: dict[str, float] = {}
    for rule, rule_r_i in activated:
        for action in rule["actions"]:
            kind = action.get("kind")
            dependencies = action.get("dependencies", [])
            missing = [
                name for name in dependencies
                if name not in state
                or (isinstance(state[name].value, str) and state[name].value in {"missing", "uncertain"})
            ]
            dep_details = [f"{name}=missing" for name in missing]
            value_risk = len(missing) / len(dependencies) if dependencies else 0.0
            rec_risk = round(1 - (1 - rule_r_i) * (1 - value_risk), 2)
            output = {
                "rule_id": rule["rule_id"],
                "name": rule["name"],
                "layer": rule.get("layer", ""),
                "general_statement": rule.get("general_statement", rule["name"]),
                "applicability": rule.get("applicability", {}),
                "type": rule["type"],
                "kind": kind,
                "effect": action.get("effect", "INFO"),
                "message": action.get("message", ""),
                "rule_r_i": rule_r_i,
                "value_risk": value_risk,
                "rec_risk": rec_risk,
                "dep_details": dep_details,
                "source": rule["theme"],
            }
            if kind == "formula":
                target = action.get("target", "")
                if target not in state or (
                    isinstance(state[target].value, str)
                    and state[target].value in {"missing", "uncertain"}
                ):
                    continue
                output.update({
                    "var": target,
                    "op": "=",
                    "violation_op": "",
                    "threshold": state[target].value,
                    "unit": state[target].unit or action.get("unit", ""),
                    "expression": action.get("expression", ""),
                })
            elif kind == "constraint":
                output.update({
                    "var": action.get("target", ""),
                    "op": action.get("safe_operator", ""),
                    "violation_op": action.get("violation_operator", ""),
                    "threshold": action.get("value"),
                    "unit": action.get("unit", ""),
                })
            else:
                output.update({"var": "", "op": "", "violation_op": "", "threshold": "", "unit": ""})
            recs.append(output)
            weight = 1.0 if rule.get("type") == "HARD" else 0.5
            risk_by_rule[rule["rule_id"]] = max(risk_by_rule.get(rule["rule_id"], 0.0), rec_risk * weight)

    # 整体 Transfer Risk = 1 - Π_rule(1 - max_action(rec_risk × ω))
    overall_tr = 0.0
    if risk_by_rule:
        prod = 1.0
        for r in risk_by_rule.values():
            prod *= (1 - r)
        overall_tr = round(1 - prod, 3)

    return recs, overall_tr


def confidence_label(risk: float) -> str:
    if risk <= 0.1: return "高"
    if risk <= 0.3: return "中高"
    if risk <= 0.5: return "中"
    if risk <= 0.7: return "低"
    return "极低"


def infer_structured(question: str, extracted: dict, rules_override: Optional[list[dict]] = None) -> dict:
    """Run the deterministic hydration inference stages from parser JSON."""
    parser_vars = dict(extracted)
    themes = parser_vars.pop("rule_themes", ["Hydration and Electrolyte Rules"])
    question_type = parser_vars.pop("question_type", "general")
    rules = list(rules_override) if rules_override is not None else retrieve_rules(
        parser_vars, themes, question, max_rules=len(ALL_RULES)
    )
    state = build_state(parser_vars)
    activated = match_rules(state, rules)
    outputs, transfer_risk = extract_recommendations(activated, state)
    return {
        "question": question,
        "question_type": question_type,
        "extracted": parser_vars,
        "state": {
            name: {"value": var.value, "source": var.source.value, "unit": var.unit}
            for name, var in sorted(state.items())
        },
        "activated_rule_ids": [rule["rule_id"] for rule, _ in activated],
        "rule_outputs": outputs,
        "transfer_risk": transfer_risk,
    }



# ============================================================
# 阶段 5: LLM 整理回答
# ============================================================

FORMAT_PROMPT = """You are a hydration and electrolyte decision-support assistant for athletes. Explain the structured result safely and clearly.

## 用户原始问题
{question}

## 推理引擎输出

**用户状态**:
{state_summary}

**匹配的规则** ({n_activated} 条):
{rule_summary}

**约束推导的营养素推荐目标**:
{rec_summary}

**整体 Transfer Risk**: {transfer_risk}（仅度量已有推荐因推断数据而出错的概率，0=完全可信, 1=基本不可信）
**未覆盖的主题**（因信息不足未能评估的维度）: {uncovered}

## 回答要求
1. Determine the answer language exclusively from the user's original question. Ignore the language of labels and values in the structured state. Write the entire answer in that language, with no headings or sentences in another language. If the question is English, every sentence and heading must be English even when the structured state contains Chinese provenance labels. Use plain language.
2. Transfer Risk 衡量的是'已有建议出错的概率'：当推荐依赖了推断值（如人群均值）而非用户实测值时，TR 升高。未覆盖主题列表是独立的信息——它告诉你哪些营养维度因信息不足完全无法评估，这不计入 TR
3. 每条建议标注可信度
4. 如果某条规则是 HARD 类型，强调其重要性
5. Do not expose rule IDs or internal engine terminology.
6. 回答长度控制在 {max_tokens} 字以内
7. 【重要】用户状态中标注"[推断-人群]"或"[推断-保守]"的值不是用户实际数据，而是人群统计均值。在回答中引用这些值时必须明确说明是"参考值/估算值"，绝不能当作用户的实测数据来陈述。如果这些值影响了某个建议，需要提醒用户实际测量后建议可能变化。
8. Never invent an exact fluid, sweat-rate, or sodium value. When measurements are missing, list the measurements needed.
9. Possible exercise-associated hyponatremia or severe heat-illness symptoms require urgent clinical assessment; do not provide self-treatment dosing.
10. Phrase advice using each activated rule's general statement, then apply only the executable behavior supported by the case. Preserve the population and context limits in applicability metadata.
11. Treat approximately 2% measured body-mass loss as a context-sensitive review flag unless additional case facts support a stronger conclusion.
12. Label an exact ACSM Table 4 grid result as an approximate literature table value. Label any bounded between-grid trilinear interpolation as an author-defined exploratory calculation that ACSM neither proposed nor validated. State that individual variance was not reported and give a condition-matched personal sweat test priority.
13. Present an assumption-adjusted value only as an exploratory sensitivity scenario. Keep it separate from the literature estimate and never convert it into an exact drinking prescription.
14. When the Table 4 input is outside 50-90 kg, 18-28 degrees C, or 8.5-15 km/h running, explain the source boundary without inventing a numeric extrapolation."""


# ============================================================
# 主入口
# ============================================================

def run(question: str):
    """处理一条自然语言问题"""
    print(f"\n{'='*60}")
    print(f"Q: {question}")
    print(f"{'='*60}")

    # Step 0: LLM 提取变量
    extracted = extract_state_from_nl(question)
    rule_themes = extracted.pop("rule_themes", ["Hydration and Electrolyte Rules"])
    extracted.pop("question_type", None)

    # Step 1: 检索规则
    rules = retrieve_rules(extracted, rule_themes, question)

    # Step 2: 构建状态
    state = build_state(extracted)

    # Step 3: 匹配规则
    activated = match_rules(state, rules)

    # Step 4: 提取推荐 + 每条独立风险 + 聚合整体 Transfer Risk
    recommendations, transfer_risk = extract_recommendations(activated, state)

    # 回答完整度独立于 TR：覆盖的主题 vs 涉及的全部主题
    covered_themes = set(r["theme"] for r, _ in activated)
    expected_themes = set(rule_themes)
    uncovered_themes = expected_themes - covered_themes

    # Step 5: 整理输出
    state_lines_measured = []
    state_lines_inferred = []
    for name, var in sorted(state.items()):
        src = var.source.value
        line = f"  {name} = {var.value} [{src}]"
        if var.source in (VarSource.MEASURED, VarSource.COMPUTED):
            state_lines_measured.append(line)
        else:
            state_lines_inferred.append(line)
    state_summary = (
        "【实测/计算值】\n" + "\n".join(state_lines_measured[:20])
        + "\n\n【推断值（来自人群参考或保守假设，非用户实际数据）】\n"
        + "\n".join(state_lines_inferred[:20])
    )

    rule_lines = []
    for rule, r_i in activated:
        conf = confidence_label(r_i)
        scope_note = rule.get("applicability", {}).get("scope_note", "")
        rule_lines.append(
            f"  [{rule['type']}/{rule.get('layer', '')}] "
            f"General: {rule.get('general_statement', rule['name'])} "
            f"| Applicability: {scope_note} "
            f"(规则自身推断占比:{r_i:.2f}, 可信度:{conf}) "
            f"→ {rule.get('action_raw', '')[:80]}"
        )

    rec_lines = []
    for rec in recommendations:
        risk_label = confidence_label(rec["rec_risk"])
        extra = ""
        if rec["dep_details"]:
            extra = f" | 计算依赖推断值: {', '.join(rec['dep_details'])}"
        rec_lines.append(
            f"  [{rec['type']}/{rec['effect']}] {rec['var']} {rec['op']} "
            f"{rec['threshold']} {rec['unit']} "
            f"(综合风险:{rec['rec_risk']:.2f}, 可信度:{risk_label}) "
            f"— {rec['message'][:60]}{extra}"
        )

    prompt = FORMAT_PROMPT.format(
        question=question,
        state_summary=state_summary,
        n_activated=len(activated),
        rule_summary="\n".join(rule_lines[:20]),
        transfer_risk=transfer_risk,
        rec_summary="\n".join(rec_lines[:20]) if rec_lines else "无",
        max_tokens=_config.get("max_tokens", 2000) - 200,
        uncovered=", ".join(sorted(uncovered_themes)) if uncovered_themes else "无",
    )

    resp = LLM_CLIENT.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=_config.get("max_tokens", 2000),
    )
    answer = resp.choices[0].message.content

    print(f"\nGlobal Transfer Risk: {transfer_risk}")
    print(f"激活规则: {len(activated)} 条")
    print(f"\n--- LLM 整理回答 ---")
    print(answer)
    print()

    return {
        "question": question,
        "extracted": extracted,
        "state": state,
        "activated_rules": activated,
        "transfer_risk": transfer_risk,
        "answer": answer,
    }


# ============================================================
# 测试
# ============================================================

if __name__ == "__main__":
    api_key = _config.get("openai_api_key", os.getenv("OPENAI_API_KEY", ""))
    if not api_key:
        print("⚠ 请在 config.json 中设置 openai_api_key")
        print("  当前 config.json 内容:")
        for k, v in _config.items():
            masked = v if k != "openai_api_key" or not v else v[:8] + "***" if len(str(v)) > 8 else "***"
            print(f"    {k}: {masked}")
    else:
        questions = [
            "我是个18岁的男性足球运动员，体重70公斤，训练日每天应该吃多少蛋白质和碳水？",
            "我是15岁女足球员，体重55公斤，身高163厘米，体脂率18%，赛季中每周训练5次每次2小时，每周1场比赛。我的训练主要在室内，现在是冬天。我不喜欢吃鱼。请全面评估我的营养需求和潜在风险。",
        ]
        for q in questions:
            run(q)
            print()
