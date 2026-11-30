# Hydration Rule Schema Version 2.0

## Design objective

Schema 2.0 separates broadly stated knowledge from the precise conditions required for deterministic execution. This permits natural general guidance while preserving population, context, and evidence boundaries for audit.

## Rule fields

| Field | Purpose |
|---|---|
| `rule_id` | Stable audit identifier |
| `schema_version` | Schema compatibility marker |
| `layer` | General safety, measurement/calculation, contextual guidance, or population safeguard |
| `general_statement` | Broadest user-facing principle supported by the evidence |
| `applicability` | Population, exercise context, environment, exclusions, and scope note |
| `condition_raw` | Human-readable executable trigger |
| `conditions` | Machine-readable deterministic trigger |
| `action_raw` | Human-readable executable behavior |
| `actions` | Machine-readable formula, advisory, requirement, or constraint |
| `vars` | Variables required or referenced by the rule |
| `general_evidence_source_ids` | Reviews or frameworks supporting the general principle and scope |

## Four layers

- `A_general_safety`: safeguards that prevent unsupported precision, overdrinking, missed urgent symptoms, and unsafe generalization.
- `B_measurement_and_calculation`: mass balance, sweat rate, sodium loss, test validity, and measurement interpretation.
- `C_contextual_guidance`: pre-exercise, during-exercise, beverage, recovery, heat, and context-sensitive threshold guidance.
- `D_population_safeguard`: explicit age or evidence-population transfer controls.

## Audit index

`hydration_electrolyte_rule_index.json` in this directory preserves two distinct evidence paths for each Rule ID:

1. `general_principle_evidence_links` traces the general statement and scope calibration to reviews or broad frameworks.
2. `executable_rule_evidence_links` traces the formula, threshold, condition, or specific action to its source document and location.

The index also records the complete applicability object, executable trigger, executable action, source population, source type, local file when available, and authoritative online record when the source was retrieved remotely.

## Expert review representation

The expert case set displays every activated rule in this order:

```text
Rule ID | GENERAL | APPLICABILITY | IF | THEN
```

Experts judge whether the expected rules are correct and complete for the case and whether the applicability statement is appropriate. This review does not replace direct source-to-rule verification.
