# OpenClaw 智能记忆中枢 - 可优化点

## 一、功能增强

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **MEMORY 留存策略** | `MEMORY.md` 无限追加会越来越大；可增加「保留最近 N 个检查点」或「按周/月归档」，或超过 M 条时压缩旧段为摘要 | 高 |
| **TASK_QUEUE 任务勾选** | ✅ 已实现：`mark_task_done(task_index=1)` 将第 N 个未完成任务勾选为已完成 | 高 |
| **决策去重/合并** | 同一会话内相似决策可合并为一条 JSON，或按日期只保留最近 N 条，减少碎片 | 中 |
| **可选 LLM 兜底** | 无 OpenClaw 时，可选调用 OpenAI/其他 API 做抽取（需配置 API Key），而不是仅规则兜底 | 中 |
| **今日摘要生成** | 每日结束时从 MEMORY 自动生成「今日摘要」一节，便于 Agent 快速回顾 | 中 |
| **省 token 上下文** | ✅ 已实现：MEMORY_INDEX.md 索引 + `get_context_for_agent(max_chars)`，Agent 只读精简上下文，完整记忆在 MEMORY/归档 | 高 |

## 二、配置与可调性

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **熔断/条数可配置** | ✅ 已实现：`MEMORY_MIN_CONTEXT_LENGTH`、`MEMORY_MAX_RECENT_LINES`、`MEMORY_MAX_DECISIONS_PER_CHECKPOINT` 环境变量 | 高 |
| **时区** | 当前用 UTC；可支持 `TZ` 或配置项，使「今日」与用户时区一致 | 低 |

## 三、CLI 与易用性

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **子命令** | 如 `python -m memory_hub checkpoint`、`python -m memory_hub task-queue --list` / `--add "xxx"` / `--done 2`，便于脚本和文档 | 中 |
| **静默模式** | `--quiet` 减少控制台输出，适合 cron | 低 |
| **健康检查** | `python -m memory_hub status` 输出 workspace 路径、最近检查点时间、决策数量等 | 低 |

## 四、可靠性与安全

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **敏感信息过滤** | 写入 MEMORY 前可选脱敏（如 API Key、token 正则替换为 `***`），避免泄露 | 中 |
| **写入原子性** | 先写临时文件再 rename，避免断电/中断导致 MEMORY.md 损坏 | 低 |
| **只读/锁** | 多进程同时跑 checkpoint 时可选文件锁，避免并发写同一文件 | 低 |

## 五、文档与协作

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **故障排查** | README 增加「无 OpenClaw 时」「MEMORY 不更新」等常见问题与解决 | 高 |
| **与 OpenClaw 协作** | 文档说明：如何把 memory_hub 作为 OpenClaw 的插件/工作目录使用，以及 session-id 对应关系 | 中 |
| **CHANGELOG** | 维护版本更新说明，便于用户判断是否要升级 | 低 |

## 六、工程化

| 优化项 | 说明 | 优先级 |
|--------|------|--------|
| **单元测试** | 对 `extract_from_context`（fallback）、`write_decision`、`run_checkpoint`（熔断/写入）写 pytest，便于 CI | 中 |
| **CI** | GitHub Actions：lint（ruff/black）+ pytest，PR 时自动跑 | 中 |
| **类型与 Lint** | 保证 `py.typed`、ruff/ mypy 通过，提升可维护性 | 低 |

---

建议优先做：**MEMORY 留存策略**、**TASK_QUEUE 勾选 API**、**熔断/条数可配置**、**README 故障排查**。需要我按其中某几项直接改代码时，可以说具体项。
