# SpectroPhon external arithmetic-conformance experiment

## Purpose

This supplementary software check tests whether the deterministic engine reproduces deposited mass-balance values in a separately sourced public workbook. Because the deposited reference uses the same equation implemented by the engine, the result is retained as an implementation-consistency check rather than primary external-validity evidence.

## Frozen design

- Source: *SpectroPhon DBM Subject Data*, DOI `10.17632/jt22782wjh.1`, version 1, CC BY 4.0.
- Source-file SHA-256: `479a34372203db550fa9d8b55c1ba7f0fe9dbaa88cb870072ea477db4a123ea3`.
- Analysis unit: one final observation from each subject block in the deposited workbook.
- Eligibility: a block must contain numeric initial and final mean body mass, initial and final water readings, and a deposited total-weight-loss reference.
- Inputs to the engine: initial mass, final mass, water consumed, 90-minute duration, and a zero urine term used specifically to reproduce the equation deposited in the workbook.
- Primary endpoint: absolute agreement within 0.001 L between engine sweat loss and the deposited reference.
- Secondary endpoint: sweat-rate agreement within 0.001 L/h after division by 1.5 h.
- Additional checks: activation of HYE-004 and HYE-005, mean absolute error, maximum absolute error, and Wilson 95% intervals for tolerance success rates.

The repository landing page describes 240 volunteers, while the downloaded version-1 workbook contains 200 identifiable subject blocks. Results use the workbook count and report this discrepancy explicitly.

## Privacy and derived data

The public workbook contains a name field despite its filename. The analysis does not read, retain, or redistribute that field. Derived rows use sequential `SP-###` identifiers and contain only the numeric variables required for evaluation.

## Interpretation

This is external arithmetic-conformance evidence. The reference is itself produced by the deposited mass-balance equation, so agreement demonstrates faithful implementation on independently collected measurements. It does not validate clinical outcomes, the wearable devices, natural-language parsing, or final advice quality.

## Execution

From the project root:

```bash
python projects/hydration_paper/scripts/evaluate_spectrophon_external.py
```

The experiment is deterministic and makes no LLM or network request. Empty generations, JSON parsing failures, token limits, API timeouts, and resume-state mixing therefore cannot affect this experiment.
