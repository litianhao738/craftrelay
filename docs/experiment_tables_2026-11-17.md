# 最新实验结果

截至 2026-11-20，表中列出指定的 **A-1** 和 B、C、H 各自最近完成的一局 Qwen 预试。A-1 是记录名，运行条件仍叫 A。

原实验方案的 **表 1 主实验** 和 **表 2 模块消融** 已按当前机制整理在 [新版实验设计](experiment_design_2026-11-19.md)。本页保留已经发生的四条预试记录。

| 记录 | 现在的条件 | 旧编号 | 代码版本 | 步数上限 | 石镐 | 铁 | 铁镐 | 钻石 | 卡住步数 | 接管比例 | 问人 | chat 请求 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A-1 | A（基础规划） | A | `64ee92c` | 150 | 39 | 81 | 109 | 111 | — | 0 | 0 | — |
| B | A + 合法性修复 | B | `d20cb58` | 200 | 38 | 81 | 110 | 112 | 18 | 0 | 0 | 439 |
| C | B + 自动进度修复、共享看板、提前派人 | C | `35388f6` + 本地改动 | 200 | 14 | 46 | 52 | 66 | 2 | 27.61% | 0 | 194 |
| H | C + 关键时刻审阅（Claude 代审） | H | `dbe4692` | 200 | 19 | 48 | 52 | 53 | 0 | 31.79% | 1 | 143 |

- A-1 沿用指定记录，取 [A 的原始统计](../results/control_qwen37plus_think_A_6a_150s_20261118/all_rounds_stats.csv) 第一条数据。该文件还有另一局，不能把两条合并后替换 A-1；缺失的卡住步数和 chat 请求保留为「—」。
- B、C、H 的阶段步数取各局 `all_rounds_stats.csv`；卡住步数和问人次数取 `intervention_summary.json`；chat 请求取 `model_usage.json`。
- 接管比例按 `committed_agent_steps / (agent_num × total_steps)` 计算。C 为 `111 / (6 × 67) = 27.61%`，H 为 `103 / (6 × 54) = 31.79%`。步号从 0 开始，C 在第 66 步采到钻石，共执行 67 步。
- H 是 **Claude 代审的预试**，`reviewer_id=claude`，回复的 `provider=claude_agent`，不能算真人审阅数据。该局只问了 1 次，选了另一个方案。
- 新版 C 使用 `qwen3.7-plus-2026-05-26`、6 个智能体、种子 4，源码指纹为 `71b26362ef3e…`。本局自动执行 8 次进度修复，提前派人 3 次。相同模型和种子的旧版 C 在第 69 步采到钻石，卡住 6 步，接管比例为 18.57%，chat 请求同为 194 次。[旧版 C 原始记录](../results/pilot2_qwen37plus_C_6a_200s_seed4_20261118/)

数据来源：

- B：[统计](../results/pilot2_qwen37plus_B_6a_200s_seed4_20261118/all_rounds_stats.csv)、[汇总](../results/pilot2_qwen37plus_B_6a_200s_seed4_20261118/intervention_summary.json)、[模型用量](../results/pilot2_qwen37plus_B_6a_200s_seed4_20261118/model_usage.json)。
- 新版 C 的原始记录包括[配置](../results/current_qwen37plus_C_6a_200s_seed4_20261119/config.json)、[里程碑统计](../results/current_qwen37plus_C_6a_200s_seed4_20261119/all_rounds_stats.csv)、[干预汇总](../results/current_qwen37plus_C_6a_200s_seed4_20261119/intervention_summary.json)、[模型用量](../results/current_qwen37plus_C_6a_200s_seed4_20261119/model_usage.json)和[逐步事件](../results/current_qwen37plus_C_6a_200s_seed4_20261119/events.jsonl)。
- H：[统计](../results/pilot7_qwen37plus_H_routes_claude_6a_200s_seed4_20261119/all_rounds_stats.csv)、[汇总](../results/pilot7_qwen37plus_H_routes_claude_6a_200s_seed4_20261119/intervention_summary.json)、[审阅回复](../results/pilot7_qwen37plus_H_routes_claude_6a_200s_seed4_20261119/reviews/review_0001.response.json)、[模型用量](../results/pilot7_qwen37plus_H_routes_claude_6a_200s_seed4_20261119/model_usage.json)。

## 当前机制

运行条件只有 A、B、C、H，定义见 `memory_system/experiments.py`：

- **A**：基础规划器和统一动作保护；记录问题，不执行额外修复。
- **B**：A + 合法性修复，最多 2 轮重规划，仍不合法时由联合验证的可修复范围 S 兜底。
- **C**：B + 自动进度修复、锁定任务、提前派人和共享看板。
- **H**：C + 关键时刻人审。不合法问题局部等待、增量复核、精简证据；进度问题不暂停团队，回复时重算方案。提前派到材料旁的人在相关审阅结束前继续原地等候。

历史原始数据保留在 `results/`，不改编号、不改写配置。旧的实验分支与旧版行为开关已从当前运行入口移除。

## 新版运行方法

```powershell
# 先预览四个条件的配对运行清单；不调用模型
python scripts\run_experiments.py --conditions A B C H --seeds 4 5 6 --repeats 2 --dry_run --results_dir results\current_matrix

# 自动条件；正式比较应使用同一代码版本、同一模型、同一组种子和步数上限
python scripts\run_experiments.py --model_profiles qwen --conditions A B C --seeds 4 5 6 --repeats 2 --results_dir results\current_auto

# H：真人审阅，按分配的种子和编号运行
python scripts\run_experiments.py --model_profiles qwen --conditions H --seeds 4 --repeats 2 --reviewer human --reviewer_id R1 --results_dir results\current_human_R1
```

每批生成 `matrix.json`、`episodes.csv`、`episodes.json`。新版每局配置记录 `mechanism_version`、`git_head` 和 `source_sha256`。断点继续用原命令加 `--resume`；仅读取已有批次的汇总用 `--summarize_only`。真人操作见 [审阅规程](review_protocol_2026-11-18.md)，实现见 [实现说明](implementation_2026-11-16.md)。
