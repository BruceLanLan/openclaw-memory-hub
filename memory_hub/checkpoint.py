# -*- coding: utf-8 -*-
"""
检查点：从近期对话/日志提取关键信息，追加到 MEMORY.md，并可选更新 TASK_QUEUE.md。
数据为空时熔断，不写入无意义内容。
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import MemoryHubConfig, get_config
from .context_extractor import extract_from_context, extract_from_file
from .decision_writer import write_decisions_from_extracted

logger = logging.getLogger(__name__)


MEMORY_HEADER = """# 智能记忆中枢 - MEMORY

由 checkpoint 自动维护，记录决策与任务关键信息。请勿手工删除整文件。

---
"""

TASK_QUEUE_HEADER = """# TASK_QUEUE - 明日/待办

由记忆中枢每日反哺生成，供 Agent 优先执行。

---
"""


def _ensure_memory_file(config: MemoryHubConfig) -> None:
    if not config.memory_file.exists():
        config.memory_file.parent.mkdir(parents=True, exist_ok=True)
        config.memory_file.write_text(MEMORY_HEADER, encoding="utf-8")


def _ensure_task_queue_file(config: MemoryHubConfig) -> None:
    if not config.task_queue_file.exists():
        config.task_queue_file.parent.mkdir(parents=True, exist_ok=True)
        config.task_queue_file.write_text(TASK_QUEUE_HEADER, encoding="utf-8")


def _append_memory_section(config: MemoryHubConfig, section: str) -> None:
    _ensure_memory_file(config)
    with open(config.memory_file, "a", encoding="utf-8") as f:
        f.write(section)


def _format_checkpoint_block(data: dict[str, Any], timestamp: str) -> str:
    extracted = data.get("extracted") or {}
    status = data.get("status", "unknown")
    block = f"\n## 检查点 {timestamp}\n\n"
    block += f"- **状态**: {status}\n\n"
    if not extracted:
        block += "（本段无关键信息，已熔断不编造）\n\n"
        return block
    for key, value in extracted.items():
        if isinstance(value, list):
            block += f"### {key}\n\n"
            for item in value[:15]:
                block += f"- {item}\n" if isinstance(item, str) else f"- {item}\n"
            block += "\n"
        elif isinstance(value, (str, int, float, bool)):
            block += f"- **{key}**: {value}\n\n"
        else:
            block += f"- **{key}**: `{value}`\n\n"
    return block


def run_checkpoint(
    context: str | Path | None = None,
    *,
    config: MemoryHubConfig | None = None,
    use_openclaw: bool = True,
    append_memory: bool = True,
    write_decisions: bool = True,
    recent_memory_path: Path | None = None,
    max_recent_lines: int = 200,
) -> dict[str, Any]:
    """
    执行一次记忆检查点：
    1. 若未传 context，则从 recent_memory_path 或今日 memory/YYYY-MM-DD.md 读取；
    2. 调用 context_extractor 提取；
    3. 若 status=empty 且无有效 extracted，则熔断不写入 MEMORY；
    4. 否则追加 MEMORY.md，并把 decisions 写入 life/decisions/*.json。
    """
    config = config or get_config()
    config.ensure_dirs()

    if context is not None:
        if isinstance(context, Path):
            result = extract_from_file(context, config=config, use_openclaw=use_openclaw)
        else:
            result = extract_from_context(context, config=config, use_openclaw=use_openclaw)
    else:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        path = recent_memory_path or config.memory_log_dir / f"{today}.md"
        if path.exists():
            lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
            recent = "\n".join(lines[-max_recent_lines:])
            result = extract_from_context(recent, config=config, use_openclaw=use_openclaw)
        else:
            result = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "empty",
                "extracted": {},
                "reason": "no_recent_memory_file",
            }

    extracted = result.get("extracted") or {}
    status = result.get("status", "unknown")

    if status == "empty" and not extracted:
        logger.info("[Checkpoint] 数据为空，熔断，不写入 MEMORY")
        return {"ok": True, "melted": True, "result": result}

    ts = result.get("timestamp", datetime.now(timezone.utc).isoformat())[:19].replace("T", " ")

    if append_memory:
        section = _format_checkpoint_block(result, ts)
        _append_memory_section(config, section)
        logger.info("[Checkpoint] 已追加 MEMORY.md")

    if write_decisions and extracted:
        n = write_decisions_from_extracted(extracted, config=config)
        if n:
            logger.info("[Checkpoint] 已写入 %d 条决策 JSON", n)

    return {
        "ok": True,
        "melted": False,
        "result": result,
        "memory_appended": append_memory,
        "decisions_written": bool(extracted and write_decisions),
    }


def append_task_queue_today(
    evolution_points: list[str],
    tomorrow_tasks: list[str],
    *,
    config: MemoryHubConfig | None = None,
) -> None:
    """每日结束时：把今日进化点和明日优化任务追加到 TASK_QUEUE.md。"""
    config = config or get_config()
    _ensure_task_queue_file(config)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    section = f"\n## {today} 反哺\n\n"
    if evolution_points:
        section += "### 今日进化点\n\n"
        for p in evolution_points[:20]:
            section += f"- {p}\n"
        section += "\n"
    if tomorrow_tasks:
        section += "### 明日/待办\n\n"
        for t in tomorrow_tasks[:20]:
            section += f"- [ ] {t}\n"
        section += "\n"
    with open(config.task_queue_file, "a", encoding="utf-8") as f:
        f.write(section)
    logger.info("[Checkpoint] 已更新 TASK_QUEUE.md")
