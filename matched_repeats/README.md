# Uniform-policy hydration comparison

The deposited comparison contains 162 distinct records: 18 constructed cases, three methods and three requested seeds. All methods use DeepSeek-V4.1-Flash, top_p=1, parsing temperature 0, initial wording 0.1, rewrite temperature 0, a 16384-token allowance, the same common-reference checker and at most two wording rewrites.

`results/` preserves the study's initial and final outputs, prompts, references, validation flags and requested seeds. The proposed verbalizer receives the full readable rules together with provenance-aware deterministic state. `common_policy.py` and `numeric_audit.py` define shared numerical support, exact unit conversions and rate-unit parsing. `summary.json` and `condition_results.csv` report every condition. The separate twenty-case parser files remain included.

Regenerate outputs into a separate directory:

```sh
python run_matched_repeats.py --config /path/to/config.json --run --output reproduced_results
```

The API configuration contains `openai_base_url` and `openai_api_key`. It is supplied locally and is not deposited. Provider sampling can vary even when the same seed is requested. Run `python analyze_results.py` to recompute the deposited study summary.
