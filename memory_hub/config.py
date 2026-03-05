# -*- coding: utf-8 -*-
"""
智能记忆中枢路径与运行配置。
支持环境变量 OPENCLAW_WORKSPACE / MEMORY_HUB_WORKSPACE，默认使用仓库根目录下的 .memory_hub。
"""

from pathlib import Path
import os


class MemoryHubConfig:
    """记忆中枢工作目录与文件路径"""

    def __init__(self, workspace: str | Path | None = None):
        if workspace is None:
            workspace = os.getenv("OPENCLAW_WORKSPACE") or os.getenv("MEMORY_HUB_WORKSPACE")
        if workspace is None:
            # 仓库根目录 = 本包所在目录的上一级，数据目录 = 根目录/.memory_hub
            root = Path(__file__).resolve().parent.parent
            workspace = root / ".memory_hub"
        self.workspace = Path(workspace)

        self.memory_file = self.workspace / "MEMORY.md"
        self.task_queue_file = self.workspace / "TASK_QUEUE.md"
        self.decisions_dir = self.workspace / "life" / "decisions"
        self.memory_log_dir = self.workspace / "memory"
        self.archives_dir = self.workspace / "life" / "archives"
        self.index_file = self.workspace / "MEMORY_INDEX.md"
        self.index_max_lines = int(os.getenv("MEMORY_INDEX_MAX_LINES", "80"))
        self.context_max_chars = int(os.getenv("MEMORY_CONTEXT_MAX_CHARS", "2500"))
        self.openclaw_bin = os.getenv("OPENCLAW_BIN", "openclaw")
        self.openclaw_session = os.getenv("OPENCLAW_SESSION_ID", "main")
        self.extract_timeout = int(os.getenv("MEMORY_EXTRACT_TIMEOUT", "30"))
        # 熔断与条数：可通过环境变量调优
        self.min_context_length = int(os.getenv("MEMORY_MIN_CONTEXT_LENGTH", "50"))
        self.max_recent_lines = int(os.getenv("MEMORY_MAX_RECENT_LINES", "200"))
        self.max_decisions_per_checkpoint = int(os.getenv("MEMORY_MAX_DECISIONS_PER_CHECKPOINT", "50"))
        # 三层记忆：MEMORY.md 超过阈值时归档到 life/archives/（参考 ClawIntelligentMemory）
        self.max_memory_chars = int(os.getenv("MEMORY_MAX_CHARS", "8000"))
        self.max_memory_sections = int(os.getenv("MEMORY_MAX_SECTIONS", "30"))

    def ensure_dirs(self) -> None:
        """确保工作目录存在"""
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.decisions_dir.mkdir(parents=True, exist_ok=True)
        self.memory_log_dir.mkdir(parents=True, exist_ok=True)
        self.archives_dir.mkdir(parents=True, exist_ok=True)


def get_config(workspace: str | Path | None = None) -> MemoryHubConfig:
    return MemoryHubConfig(workspace=workspace)
