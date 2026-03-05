# 参考：ClawIntelligentMemory 与 openclaw-memory-hub 对照

[ClawIntelligentMemory](https://github.com/denda188/ClawIntelligentMemory) 是 OpenClaw 智能记忆系统 2.0 的完整实施指南（约 87 stars），采用**三层记忆架构**与多脚本协同。本文说明 openclaw-memory-hub 与之的对应关系与可搭配方式。

## 一、架构对照

| ClawIntelligentMemory | openclaw-memory-hub | 说明 |
|-----------------------|---------------------|------|
| 第一层：每日日志 `memory/YYYY-MM-DD.md` | `memory/YYYY-MM-DD.md` | 一致，按日原始日志 |
| 第二层：精选记忆 `MEMORY.md`（<2500 字符） | `MEMORY.md`，可配置 `MEMORY_MAX_CHARS` / `MEMORY_MAX_SECTIONS`，超限自动归档 | 本库用字符数/段落数双阈值，归档到 `life/archives/` |
| 第三层：长期归档 `life/archives/` | `life/archives/`，检查点归档为 `memory-archive-YYYY-MM-DD.md` | 一致 |
| 决策日志 `life/decisions/` + index.json | `life/decisions/*.json`，无 index，有 `create_decision()` 对齐其字段 | 本库用单文件 per 决策，可选后续加 index |
| 动机系统 achievements/streaks/milestones | 未实现 | 可后续按需加 |
| 模式提取 / 知识验证 / 夜间优化 等脚本 | 未实现 | 参考其 README 自建或扩展本库 |

## 二、本库已对齐的能力

1. **三层记忆**：每日日志 → MEMORY.md（可配置上限）→ 超限自动归档到 `life/archives/`。
2. **决策可追溯**：`create_decision(title, context=, options=, selected=, reason=, expected_outcome=, decision_type=, tags=)` 与 ClawIntelligentMemory 的 `create_decision` 字段对齐。
3. **健康检查**：`python -m memory_hub status`（及 `get_status()`）输出工作目录、MEMORY 大小、检查点数、最近检查点、决策条数、TASK_QUEUE 与归档目录，便于做「记忆健康看板」。
4. **检查点**：每 6 小时从当日日志提取关键信息写入 MEMORY，支持 OpenClaw 或本地规则兜底；数据为空熔断。

## 三、环境变量（与 ClawIntelligentMemory 可共用目录）

若你已按 ClawIntelligentMemory 创建 `.../Space/`，可将本库工作目录指过去，共用同一套 `memory/`、`MEMORY.md`、`life/decisions/`、`life/archives/`：

```bash
export OPENCLAW_WORKSPACE="/path/to/Space"
# 可选：MEMORY 留存
export MEMORY_MAX_CHARS="8000"
export MEMORY_MAX_SECTIONS="30"
```

本库的检查点脚本可与其 `checkpoint-memory-llm.sh` 二选一或并存（例如本库用 OpenClaw Agent 抽取，ClawIntelligentMemory 用 Ollama/qwen3）。

## 四、扩展建议（向 ClawIntelligentMemory 看齐）

- **动机系统**：在 `life/motivation/` 下维护 `achievements.json`、`streaks.json`、`milestones.json`，并写小脚本统计/展示。
- **模式提取**：每周从 `memory/*.md` 做主题/工具/问题抽取，写入 `life/archives/weekly/`。
- **知识验证**：定期检测 MEMORY 中过时/孤立/重复内容，生成清理报告。
- **夜间优化**：定时任务中调用本库 `get_status()`，根据 MEMORY 大小与磁盘等决定是否归档或清理。

以上能力在 [OPTIMIZATION.md](OPTIMIZATION.md) 中有列表，可按优先级逐步实现。
