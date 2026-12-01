# Source-grounded hydration decision support

Artifacts for **Source-Grounded Neuro-Symbolic Decision Support with Explicit Safeguards for Traceable Hydration Guidance**, by Ryan Xu, Rui Hong and Guan Wang.

## Contents

| Artifact | Location |
|---|---|
| Full 35-rule tables for both evaluated rule versions: thresholds, source locators and original review decisions | `Full_35_Rule_Tables.md` |
| Original executable rules, source audit index and schema | `knowledge_base/` |
| Author-revised rule corpus, source index and variable definitions | `knowledge_base/revised_corpus/` |
| Deterministic engine, comparison and parser scripts, 20 unit tests and rule-closure audit | `code/` |
| Constructed cases and frozen original evaluation outputs | `case_sets/`, `results/` |
| Updated three-run uniform-validator comparison: 162 complete condition records, shared relevance prompts, settings, summaries and twenty fresh parser records | `matched_repeats/` |
| Common-reference and derivable-number traceability analysis | `Recompute_Common_Reference.py`, `Common_Reference_Trace.csv` |
| Designated parser-field errors | `Parser_Safety_Critical_Fields.csv` |
| Descriptive proportion intervals | `Recompute_Intervals.py`, `Descriptive_Wilson_Intervals.csv` |
| File checksums | `FILE_INTEGRITY_SHA256.csv` |

The original and author-revised rule corpora retain separate version identities. The 162 repeated conditions use the original corpus, 18 cases, three arms and three requested seeds. See `REPRODUCIBILITY.md` for reproduction commands and source-data access.

`matched_repeats/generation_metadata.csv` records the model identifiers, sampling settings and completion status of generation stages. The complete condition records retain the prompts, parsed/reference state, initial and final answers, checks and rewrite count used in the analysis.

Third-party material retains its original terms. Cite the manuscript, evidence sources and datasets when using their material. A separate open-source license for the authors' code has not been assigned.
