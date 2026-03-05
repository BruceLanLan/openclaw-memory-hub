# -*- coding: utf-8 -*-
"""
对话上下文智能提取器。优先用 OpenClaw Agent 抽取关键信息为 JSON；
无 OpenClaw 或超时时用本地规则兜底。数据为空时熔断，不编造内容。
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import MemoryHubConfig, get_config

logger = logging.getLogger(__name__)


def extract_from_context(
    context: str,
    *,
    config: MemoryHubConfig | None = None,
    use_openclaw: bool = True,
) -> dict[str, Any]:
    """
    从对话/日志上下文中提取关键信息，只输出结构化 JSON。
    - context 过短或为空：返回 status=empty，不调用 OpenClaw（数据为空熔断）。
    - OpenClaw 可用：用 agent 提取 JSON。
    - 不可用或超时：fallback 仅做简单键值/列表抽取，不编造内容。
    """
    config = config or get_config()
    context = (context or "").strip()
    min_len = getattr(config, "min_context_length", 50)

    if len(context) < min_len:
        logger.debug("[ContextExtractor] 上下文过短，熔断，不提取")
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "empty",
            "extracted": {},
            "reason": "context_too_short",
        }

    if use_openclaw:
        out = _extract_via_openclaw(context, config)
        if out["status"] in ("success", "fallback"):
            return out

    return _extract_local_fallback(context, config)


def _extract_via_openclaw(context: str, config: MemoryHubConfig) -> dict[str, Any]:
    """通过 openclaw agent 提取 JSON。"""
    prompt = (
        "从以下对话/日志中提取关键信息，只输出纯 JSON，不要 markdown 代码块。"
        "字段示例：decisions（决策列表）、tasks_done（已完成任务）、issues（问题）、next_steps（下一步）。"
        "若无可提取内容则输出空对象 {}。\n\n"
        f"{context[:8000]}"
    )
    try:
        result = subprocess.run(
            [
                config.openclaw_bin,
                "agent",
                "--local",
                "--session-id",
                config.openclaw_session,
                "--prompt",
                prompt,
            ],
            capture_output=True,
            text=True,
            timeout=config.extract_timeout,
            cwd=config.workspace if config.workspace.exists() else None,
        )
        raw = (result.stdout or "").strip()
        if not raw:
            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "fallback",
                "extracted": {},
                "reason": "openclaw_empty_stdout",
            }
        clean = raw.replace("```json", "").replace("```", "").strip()
        match = re.search(r"\{[\s\S]*\}", clean)
        json_str = match.group(0) if match else clean
        extracted = json.loads(json_str)
        if not isinstance(extracted, dict):
            extracted = {"raw_summary": str(extracted)}
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "success",
            "extracted": extracted,
        }
    except subprocess.TimeoutExpired:
        logger.warning("[ContextExtractor] OpenClaw 超时，走本地兜底")
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "fallback",
            "extracted": {},
            "reason": "timeout",
        }
    except FileNotFoundError:
        logger.debug("[ContextExtractor] 未找到 openclaw，走本地兜底")
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "fallback",
            "extracted": {},
            "reason": "openclaw_not_found",
        }
    except Exception as e:
        logger.warning("[ContextExtractor] OpenClaw 异常: %s", e)
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "fallback",
            "extracted": {"issues": [str(e)]},
            "reason": "exception",
        }


def _extract_local_fallback(context: str, config: MemoryHubConfig) -> dict[str, Any]:
    """本地兜底：仅做简单规则抽取，不编造。"""
    extracted: dict[str, Any] = {}
    lines = [ln.strip() for ln in context.splitlines() if ln.strip()]
    decisions: list[str] = []
    tasks: list[str] = []
    for line in lines:
        if re.search(r"决策|决定|decision", line, re.I):
            decisions.append(line[:500])
        if re.search(r"任务|完成|done|todo", line, re.I):
            tasks.append(line[:500])
    if decisions:
        extracted["decisions"] = decisions[:20]
    if tasks:
        extracted["tasks_done"] = tasks[:20]
    if not extracted:
        extracted["snippet"] = context[:1500]
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "fallback",
        "extracted": extracted,
    }


def extract_from_file(path: str | Path, **kwargs: Any) -> dict[str, Any]:
    """从文件读取内容并做智能提取。文件不存在或为空则熔断。"""
    path = Path(path)
    if not path.exists():
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "empty",
            "extracted": {},
            "reason": "file_not_found",
        }
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    return extract_from_context(text, **kwargs)
