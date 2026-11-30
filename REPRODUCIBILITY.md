# Franklin Open Reproducibility Package

## Purpose

This package contains the minimum author-controlled dataset, frozen model outputs, rule-base artifacts, and analysis code needed to inspect the results reported in the accompanying hydration decision-support manuscript. The files support audit of the 35-rule architecture, deterministic regression tests, natural-language parsing evaluation, the 18-case three-system comparison, paired output validation and executor conformance testing with a fixed parser state, numeric traceability analysis, sensitivity analysis based on the published reference table, arithmetic analysis using published measurements, and a supplementary software consistency check.

The package is designed for manuscript review and reproducibility. It contains no API credentials, direct personal identifiers, confidential expert-review forms, or copyrighted article PDFs.

## Package contents

### `knowledge_base/`

- `hydration_electrolyte_rules.json`: Human-readable structured representation of the 35 hydration and electrolyte rules.
- `hydration_runtime_rule_index.json`: Executable rule representation used by the deterministic inference engine.
- `hydration_electrolyte_rule_audit_index.json`: Rule-to-source audit index with citations, evidence locators, evidence summaries, and an anonymized record of external review.
- `hydration_electrolyte_rules.md`: English rendering of the rules for human inspection.
- `hydration_rule_schema_v2.md`: Description of the rule schema and operational fields.

### `case_sets/`

- `synthetic_regression_cases_46.xlsx`: Forty-six author-constructed regression cases used to test rule reachability and deterministic behavior.
- `parser_benchmark_cases_20.xlsx`: Twenty author-constructed natural-language cases with reference variables for parser evaluation.
- `current_comparison_cases_18.xlsx`: Eighteen author-constructed cases used in the current three-system comparison.
- `reasoning_stress_cases_16.xlsx`: Sixteen author-constructed cases based on the implemented specification, used for Rule-ID and calculation conformance testing with a fixed parser state.

The case labels are author-defined reference labels for system evaluation. They are not clinical diagnoses and are not presented as an independently expert-validated gold standard.

### `results/current_35_rule_comparison/`

- `outputs.xlsx`: Frozen outputs for the pure LLM, rule-prompted LLM, and proposed full system across the 18 comparison cases.
- `evaluation.xlsx`: Case-level screening and aggregate evaluation derived from the frozen outputs.
- `numeric_trace_audit.xlsx`: Audit linking numerical statements in generated answers to the case input, supplied evidence, or deterministic structured state.

### `results/validator_ablation/`

- `outputs.xlsx`: Frozen paired unvalidated and validation-enabled outputs for the rule-prompted and neuro-symbolic architectures across the same 18 cases. Each pair shares one generated answer.
- `evaluation.xlsx`: Case-level numeric traceability audit, architecture summaries, and paired validation effects. The unvalidated and validation-enabled rows share a written numeric-fidelity instruction; the paired contrast estimates the incremental effect of automated checking and bounded rewriting. Runtime contract pass uses literal numeric support in the case plus prompt or serialized deterministic state. The normalized traceability audit applies normalized token matching and can recognize additional typed structured-state representations. These are reported as separate endpoints. The analysis does not evaluate clinical correctness, preservation of answer completeness after rewriting, or symbolic execution in isolation.

### `results/executor_conformance/`

- `outputs.xlsx`: Generative and deterministic execution records with a fixed parser state, prompts, explicit schema status, and the shared typed value/unit representation used for scoring. Mechanical unit assignment preserves executor-produced values.
- `evaluation.xlsx`: One scored record per executor and case, with schema validity, mean per-case Rule-ID precision/recall/F1, and prespecified task-relevant calculation matching. Schema failures remain in the denominator with zero credit. Actions, missing inputs, answer concepts, verbalization, and validator behavior are outside these endpoints.

### `results/parser_benchmark/`

- `outputs.xlsx`: Frozen parser outputs for the 20-case benchmark.
- `evaluation.xlsx`: Variable-level parser scoring.
- `error_propagation_deterministic.xlsx`: Deterministic comparison of author-reference and parsed states.
- `error_propagation_paired_answers.xlsx`: Frozen paired verbalizations used to examine downstream propagation.

### `results/reference_grid/`

- `evaluation_summary_and_rows.xlsx`: Row-level and aggregate evaluation of the sensitivity component based on the published reference table.

### `results/measurement_derived/`

- `measurement_derived_results.csv`: Eighty participant-interval calculations derived from the source measurements, including baseline mass, measured mass, mass loss, percentage loss, and the context-sensitive review flag.
- `measurement_derived_summary.json`: Aggregate counts and the final-interval range and mean reported in the manuscript.

### `results/spectrophon_external/` (supplementary software check)

- `EXPERIMENT_PROTOCOL.md`: Frozen purpose, eligibility criteria, endpoints, privacy handling, and interpretation boundary.
- `spectrophon_external_results.csv`: Identifier-free participant-level inputs, deterministic outputs, errors, tolerance results, and rule activations.
- `spectrophon_external_summary.json`: Aggregate implementation-consistency endpoints reported in the supplementary material.

### `data/`

- `acsm_source_table_reference_grid.csv`: Machine-readable transcription of 24 approximate sweat-rate predictions reported in the ACSM position stand by Sawka et al. (2007), together with three author-defined interpolation test points. This is a literature reference grid rather than participant-level raw data. The original source is: Sawka MN, Burke LM, Eichner ER, et al. *Exercise and Fluid Replacement*. Medicine & Science in Sports & Exercise. 2007;39(2):377-390. https://doi.org/10.1249/mss.0b013e31802ca597

### `code/`

- `projects/general_nutrition_agent/engine/inference_agent.py`: Shared deterministic inference implementation.
- `projects/hydration_paper/scripts/`: Rule-closure checks, unit tests, comparison runners, scoring scripts, parser analysis, numeric traceability audit, and reference-table evaluation.
- `config.example.json`: Credential-free example configuration for optional API reruns.
- `requirements.txt`: Python dependencies used by the supplied scripts.

The knowledge-base and reference-table files required by the scripts are mirrored under `code/projects/hydration_paper/` so the code directory is self-contained. The authoritative review copies remain in the package-level `knowledge_base/` and `data/` directories.

## Reproducing analyses without an API

Run these commands from the `code/` directory. They use only the included files and write recomputed workbooks to a temporary location.

```bash
python -m pip install -r requirements.txt
python -m unittest projects.hydration_paper.scripts.test_hydration_engine
python projects/hydration_paper/scripts/audit_hydration_rule_closure.py
python projects/hydration_paper/scripts/evaluate_hydration_comparison.py --input ../results/current_35_rule_comparison/outputs.xlsx --cases ../case_sets/current_comparison_cases_18.xlsx --output /tmp/recomputed_comparison_evaluation.xlsx
python projects/hydration_paper/scripts/evaluate_current_trace_fidelity.py --input ../results/current_35_rule_comparison/outputs.xlsx --cases ../case_sets/current_comparison_cases_18.xlsx --output /tmp/recomputed_numeric_trace_audit.xlsx
python projects/hydration_paper/scripts/evaluate_validator_ablation.py --input ../results/validator_ablation/outputs.xlsx --output /tmp/recomputed_validator_ablation_evaluation.xlsx
python projects/hydration_paper/scripts/evaluate_executor_isolation.py --input ../results/executor_conformance/outputs.xlsx --cases ../case_sets/reasoning_stress_cases_16.xlsx --output /tmp/recomputed_executor_conformance.xlsx
python projects/hydration_paper/scripts/evaluate_table4_extension.py --input ../results/reference_grid/evaluation_summary_and_rows.xlsx --output /tmp/recomputed_reference_grid_evaluation.xlsx
python projects/hydration_paper/scripts/analyze_parser_error_propagation.py --input ../results/parser_benchmark/outputs.xlsx --output /tmp/recomputed_parser_propagation.xlsx
```

If the source measurement CSV has been obtained under its provider's terms, reproduce the row-level and aggregate arithmetic analysis using published measurements with:

```bash
python projects/hydration_paper/scripts/evaluate_measurement_derived.py --input /path/to/dehydration_estimation.csv --output-dir /tmp/recomputed_measurement_derived
```

The SpectroPhon analysis can be reproduced after downloading version 1 of `hydrometer (subject no ID).xlsx` from doi:10.17632/jt22782wjh.1:

```bash
python projects/hydration_paper/scripts/evaluate_spectrophon_external.py --input /path/to/hydrometer.xlsx --output-dir /tmp/recomputed_spectrophon
```

The script verifies the deposited file's SHA-256 before analysis.

The frozen output workbooks permit verification of the reported analyses without contacting an external model endpoint. Re-running model generation is optional and may produce different wording or outcomes if the endpoint, model build, or serving configuration differs.

Some frozen structured records contain six legacy Chinese provenance enum values. They mean: `实测` = measured, `计算` = computed, `文献表格` = literature table, `作者定义的探索性插值` = author-defined exploratory interpolation, `假设修正` = assumption-adjusted, and `未知` = unknown. These machine-state values are preserved to keep the frozen records faithful to the analyzed run; all case text, rule content, answer text, and documentation are in English.

## Optional API reruns

Copy `config.example.json` to a location outside the package, insert an authorized endpoint, API key, and frozen model identifier, and pass that file through each runner's `--config` argument. Keep credentials outside any uploaded archive.

## Third-party material and access notes

Published article PDFs are cited in the audit index and remain available through their publishers or repositories. They are omitted from this package because their redistribution rights are separate from the authors' dataset.

The participant-level exercise measurements used for the independent arithmetic evaluation originated from Ring et al. (2015), *On Sweat Analysis for Quantitative Estimation of Dehydration during Physical Exercise*. Derived calculation outputs and the analysis script are included. Obtain Quantitative Dehydration Estimation v1.0.0 from https://physionet.org/content/qde/1.0.0/ (DOI 10.13026/C23082), under the Open Data Commons Attribution License v1.0. Use the provided source CSV with the measurement-analysis command above.

The second external dataset is Kirby M. *SpectroPhon DBM Subject Data*, version 1, Mendeley Data, doi:10.17632/jt22782wjh.1, licensed CC BY 4.0. Its source workbook is linked rather than redistributed because it contains a name field despite its filename. The included derived results retain only sequential study-local identifiers and required numerical fields.

## Rule versions and repeated comparisons

`knowledge_base/revised_corpus/` contains the author-revised executable rules, source index and variable definitions. Full tables for both versions retain the original reviewers' decisions in `Full_35_Rule_Tables.md`.

Run `python analyze_results.py` from `matched_repeats/` to recompute its summaries from the 162 complete condition records. Sampling settings are in `protocol.json`; generation-stage model settings and finish status are in `generation_metadata.csv`. Optional generation reruns use `python run_matched_repeats.py --config /path/to/config.json --run`. The frozen runner retains its own required code modules.

Run `python Recompute_Common_Reference.py` and `python Recompute_Intervals.py` from the repository root to reproduce their corresponding tables.

`FILE_INTEGRITY_SHA256.csv` identifies every file by path, byte size and SHA-256. `CITATION.cff` supplies manuscript metadata.
