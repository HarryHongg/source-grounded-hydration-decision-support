# 全量重跑

本轮采用相关性约束更明确的共享提示词，完整运行18题三系统三轮比较及20题解析基准。`prompt_policy.json`保存共享要求，`code/projects/hydration_paper/scripts/run_hydration_comparison.py`包含实际语言模板。规则与确定性计算沿用原版本。

运行：

```bash
python run_matched_repeats.py --config /path/to/config.json --workers 6 --run
python analyze_results.py
python run_parser.py --config /path/to/config.json
python evaluate_parser.py
```

`run_parser.py`读取本地`parser_cases.xlsx`；接口配置由`--config`提供。配置文件和凭据保留在实验目录之外。

`results/`保存逐条件最终记录、逐阶段完成输出和请求错误记录，`parser_results/`保存20题解析。每个阶段保留首个在固定预算和预定重试次数内完成的输出。质量评分材料在专家评审目录中，预先固定第一轮，不按表现挑选。
