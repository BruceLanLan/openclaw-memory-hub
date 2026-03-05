# -*- coding: utf-8 -*-
# OpenClaw 智能记忆中枢 - 灵魂层记忆闭环
# 所有思考、任务、决策接入 life/decisions + MEMORY.md + TASK_QUEUE.md

from .config import MemoryHubConfig, get_config
from .context_extractor import extract_from_context
from .decision_writer import write_decision
from .checkpoint import run_checkpoint

__all__ = [
    "MemoryHubConfig",
    "get_config",
    "extract_from_context",
    "write_decision",
    "run_checkpoint",
]

__version__ = "0.1.0"
