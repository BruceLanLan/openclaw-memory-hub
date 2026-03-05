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


def _update_memory_index(config: MemoryHubConfig, result: dict[str, Any], ts: str) -> None:
    """
    更新 MEMORY_INDEX.md：将本检查点的关键信息压成一行一条，便于省 token 回顾。
    索引保留最近 index_max_lines 条，旧条目自动丢弃。
    """
    index_file = getattr(config, "index_file", config.workspace / "MEMORY_INDEX.md")
    max_lines = getattr(config, "index_max_lines", 80)
    extracted = result.get("extracted") or {}
    lines: list[str] = []
    for key in ("decisions", "tasks_done", "next_steps", "issues"):
        items = extracted.get(key)
        if not isinstance(items, list):
            continue
        prefix = key[:1].upper() + key[1:].replace("_", " ")
        for item in items[:5]:
            one = item if isinstance(item, str) else str(item)
            one = one.strip()[:200].replace("\n", " ")
            if one:
                lines.append(f"- [{ts[:10]}] {prefix}: {one}")
    if not lines:
        return
    config.workspace.mkdir(parents=True, exist_ok=True)
    header = "# 记忆索引（省 token 用，仅保留要点）\n\n"
    if index_file.exists():
        content = index_file.read_text(encoding="utf-8")
        if header in content:
            rest = content.split(header, 1)[-1].strip()
            existing = [l for l in rest.splitlines() if l.strip() and l.strip().startswith("-")]
        else:
            existing = []
    else:
        existing = []
    existing.extend(lines)
    if len(existing) > max_lines:
        existing = existing[-max_lines:]
    index_file.write_text(header + "\n".join(existing) + "\n", encoding="utf-8")
    logger.debug("[Checkpoint] 已更新 MEMORY_INDEX.md")


def _append_memory_section(config: MemoryHubConfig, section: str) -> None:
    _ensure_memory_file(config)
    with open(config.memory_file, "a", encoding="utf-8") as f:
        f.write(section)
    _trim_memory_if_needed(config)


def _trim_memory_if_needed(config: MemoryHubConfig) -> None:
    """
    三层记忆：若 MEMORY.md 超过 max_memory_chars 或 max_memory_sections，
    将最旧的检查点段落归档到 life/archives/YYYY-MM-DD.md，保持 MEMORY 精简。
    """
    if not config.memory_file.exists():
        return
    text = config.memory_file.read_text(encoding="utf-8")
    max_chars = getattr(config, "max_memory_chars", 8000)
    max_sections = getattr(config, "max_memory_sections", 30)
    if len(text) <= max_chars:
        return
    parts = text.split("\n## 检查点 ")
    if len(parts) <= 1:
        return
    header = parts[0].strip()
    sections = ["\n## 检查点 " + p for p in parts[1:]]
    while len(sections) > 1 and (len(header) + sum(len(s) for s in sections) > max_chars or len(sections) > max_sections):
        oldest = sections.pop(0)
        archive_dir = getattr(config, "archives_dir", config.workspace / "life" / "archives")
        archive_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        archive_file = archive_dir / f"memory-archive-{today}.md"
        if archive_file.exists():
            with open(archive_file, "a", encoding="utf-8") as f:
                f.write(oldest)
        else:
            archive_file.write_text("# MEMORY 归档\n\n" + oldest.strip() + "\n\n", encoding="utf-8")
        logger.info("[Checkpoint] 已归档一段检查点到 %s", archive_file.name)
    new_content = header + "".join(sections)
    config.memory_file.write_text(new_content, encoding="utf-8")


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
    max_recent_lines: int | None = None,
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
    if max_recent_lines is None:
        max_recent_lines = getattr(config, "max_recent_lines", 200)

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
        _update_memory_index(config, result, ts)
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


def mark_task_done(
    task_index: int = 1,
    *,
    config: MemoryHubConfig | None = None,
) -> bool:
    """
    把 TASK_QUEUE.md 中第 task_index 个未完成任务 `- [ ]` 勾选为 `- [x]`（从 1 开始计数）。
    返回是否成功勾选。
    """
    config = config or get_config()
    if not config.task_queue_file.exists():
        return False
    text = config.task_queue_file.read_text(encoding="utf-8")
    n = 0
    lines = []
    for line in text.splitlines():
        if line.strip().startswith("- [ ]"):
            n += 1
            if n == task_index:
                line = line.replace("- [ ]", "- [x]", 1)
        lines.append(line)
    if n < task_index:
        return False
    config.task_queue_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("[Checkpoint] 已勾选任务 #%s", task_index)
    return True


def get_status(config: MemoryHubConfig | None = None) -> dict[str, Any]:
    """
    健康检查：返回 workspace 路径、MEMORY 大小与检查点数、决策数量、TASK_QUEUE 状态等。
    可用于 CLI「python -m memory_hub status」或与 ClawIntelligentMemory 风格的健康看板对接。
    """
    config = config or get_config()
    status: dict[str, Any] = {
        "workspace": str(config.workspace),
        "memory_file": str(config.memory_file),
        "memory_size_chars": 0,
        "memory_sections": 0,
        "last_checkpoint": None,
        "decisions_count": 0,
        "task_queue_exists": config.task_queue_file.exists(),
        "archives_dir": str(getattr(config, "archives_dir", config.workspace / "life" / "archives")),
    }
    if config.memory_file.exists():
        text = config.memory_file.read_text(encoding="utf-8")
        status["memory_size_chars"] = len(text)
        status["memory_sections"] = text.count("\n## 检查点 ")
        if "\n## 检查点 " in text:
            parts = text.split("\n## 检查点 ")[1:]
            if parts:
                first_line = parts[-1].strip().split("\n")[0]
                status["last_checkpoint"] = first_line.replace("## 检查点 ", "").strip()[:19]
    if config.decisions_dir.exists():
        status["decisions_count"] = len(list(config.decisions_dir.glob("*.json")))
    return status


def get_context_for_agent(
    max_chars: int | None = None,
    *,
    config: MemoryHubConfig | None = None,
    include_index: bool = True,
    include_recent_memory: bool = True,
    include_task_queue: bool = True,
) -> str:
    """
    生成供 Agent 使用的精简上下文，在「记住一切」的前提下尽量省 token。
    优先：记忆索引（MEMORY_INDEX）→ 最近检查点（MEMORY 尾部）→ 待办（TASK_QUEUE 尾部），
    总长度不超过 max_chars（默认从 config.context_max_chars 或 2500 读取）。
    """
    config = config or get_config()
    limit = max_chars if max_chars is not None else getattr(config, "context_max_chars", 2500)
    parts: list[str] = []

    if include_index:
        index_file = getattr(config, "index_file", config.workspace / "MEMORY_INDEX.md")
        if index_file.exists():
            idx_text = index_file.read_text(encoding="utf-8").strip()
            if len(idx_text) > limit // 2:
                idx_text = "\n".join(idx_text.splitlines()[-40:])
            if idx_text:
                parts.append("## 记忆索引\n" + idx_text)

    if include_recent_memory and config.memory_file.exists():
        text = config.memory_file.read_text(encoding="utf-8")
        if "\n## 检查点 " in text:
            sections = text.split("\n## 检查点 ")[1:]
            recent = "\n## 检查点 " + "\n## 检查点 ".join(sections[-2:])
            if len(recent) > limit // 2:
                recent = "\n## 检查点 " + sections[-1]
            parts.append("## 最近检查点\n" + recent.strip())
        else:
            tail = text[-2000:] if len(text) > 2000 else text
            parts.append("## 最近记忆\n" + tail.strip())

    if include_task_queue and config.task_queue_file.exists():
        tq = config.task_queue_file.read_text(encoding="utf-8").strip()
        lines = tq.splitlines()
        last_section: list[str] = []
        for line in reversed(lines):
            last_section.append(line)
            if line.strip().startswith("## ") and len(last_section) > 1:
                break
        if last_section:
            block = "\n".join(reversed(last_section))
            if len(block) > 600:
                block = "\n".join(block.splitlines()[:25])
            parts.append("## 待办\n" + block)

    out = "\n\n".join(parts)
    if len(out) > limit:
        out = out[: limit - 20] + "\n\n...(已截断)"
    return out.strip()
