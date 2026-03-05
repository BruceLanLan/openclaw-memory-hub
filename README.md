# OpenClaw 智能记忆中枢

> 给 AI Agent（MiniMax / OpenClaw / Claude 等）装上「灵魂中枢」：把思考、任务、决策全部接入记忆闭环，可追溯、可反哺，数据为空时熔断不编造。

[English](#english) | 中文

---

## 功能

| 功能 | 说明 |
|------|------|
| **对话上下文智能提取** | 优先用 OpenClaw Agent 抽成 JSON；未安装或超时则本地规则兜底 |
| **决策落 JSON** | `life/decisions/*.json`，每条决策可追溯 |
| **检查点写 MEMORY** | 每次 checkpoint 追加一节到 `MEMORY.md`，不覆盖 |
| **数据为空熔断** | 上下文过短或无可提取内容时不写 MEMORY，不编造 |
| **每日反哺 TASK_QUEUE** | 可调用 `append_task_queue_today()` 写明日/待办 |

## 安装

- **Python 3.9+**，无第三方依赖（仅标准库）。
- 可选：安装 [OpenClaw](https://github.com/open-claw/openclaw) 以使用 Agent 做智能抽取；不装则自动走本地规则兜底。

```bash
git clone https://github.com/YOUR_USERNAME/openclaw-memory-hub.git
cd openclaw-memory-hub
# 可选：在虚拟环境中以可编辑方式安装，便于在其他项目里 import
# python3 -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
# pip install -e .
```
不安装也可直接在本仓库根目录执行 `python -m memory_hub`。

## 快速开始

### 1. 环境变量（可选）

```bash
export OPENCLAW_WORKSPACE="/path/to/your/workspace"   # 与 OpenClaw 共用目录
# 或
export MEMORY_HUB_WORKSPACE="/path/to/.memory_hub"
export OPENCLAW_BIN="openclaw"
export OPENCLAW_SESSION_ID="main"
```

不设置时，数据目录默认为**当前仓库根目录下的 `.memory_hub`**。

### 2. 执行检查点

```bash
# 在仓库根目录
python -m memory_hub

# 从指定文件读取上下文
python -m memory_hub --context-file ./memory/2025-03-05.md

# 不使用 OpenClaw，仅本地规则兜底
python -m memory_hub --no-openclaw
```

### 3. 定时任务（如每 6 小时）

```bash
crontab -e
# 添加（请改路径）：
0 */6 * * * cd /path/to/openclaw-memory-hub && python -m memory_hub >> .memory_hub/checkpoint.log 2>&1
```

或使用脚本：

```bash
chmod +x scripts/checkpoint_memory_llm.sh
# cron: 0 */6 * * * /path/to/openclaw-memory-hub/scripts/checkpoint_memory_llm.sh
```

## 目录结构（自动创建）

```
.memory_hub/                    # 或由 OPENCLAW_WORKSPACE 指定
├── MEMORY.md                   # 检查点追加的可读记忆
├── TASK_QUEUE.md               # 每日反哺的明日/待办
├── life/
│   └── decisions/              # 决策 JSON
│       └── dec_20250305_120000.json
└── memory/                     # 按日期的原始对话/日志（可选）
    └── 2025-03-05.md
```

## 验证是否生效

1. **决策 JSON**：`ls .memory_hub/life/decisions/`，查看最新文件内容。
2. **运行检查点**：`python -m memory_hub`，看是否追加 `MEMORY.md`。
3. **MEMORY.md**：查看最新一节「检查点 YYYY-MM-DD HH:MM:SS」。
4. **TASK_QUEUE.md**：查看今日反哺的「明日/待办」。

## 喂给 Agent 的 Prompt

见 [PROMPT_MEMORY_HUB.md](PROMPT_MEMORY_HUB.md)，复制进 MiniMax/OpenClaw 即可要求其所有工作、思考、任务接入本记忆闭环。

## API 示例

```python
from memory_hub import get_config, extract_from_context, write_decision, run_checkpoint
from memory_hub.checkpoint import append_task_queue_today

# 从一段对话提取并跑一次检查点
ctx = "用户：明天把风控阈值调高。Agent：已记录，明日执行。"
run_checkpoint(context=ctx)

# 写单条决策
write_decision({"action": "调高风控阈值", "reason": "用户要求", "due": "明日"})

# 每日结束时反哺
append_task_queue_today(
    evolution_points=["今日完成策略学习 3 条"],
    tomorrow_tasks=["调高风控阈值", "回测新策略"],
)
```

## License

MIT

---

## English

**OpenClaw Memory Hub** — A minimal “soul layer” memory loop for AI agents: decisions → JSON, checkpoints → MEMORY.md, daily feedback → TASK_QUEUE.md. Empty data triggers a circuit breaker (no hallucination). Works with or without OpenClaw; fallback uses local rule-based extraction. Python 3.9+, no extra deps.

Install: `pip install -e .` (optional). Run: `python -m memory_hub` from repo root. See README above for env vars and cron.
