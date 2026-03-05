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
        self.openclaw_bin = os.getenv("OPENCLAW_BIN", "openclaw")
        self.openclaw_session = os.getenv("OPENCLAW_SESSION_ID", "main")
        self.extract_timeout = int(os.getenv("MEMORY_EXTRACT_TIMEOUT", "30"))

    def ensure_dirs(self) -> None:
        """确保工作目录存在"""
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.decisions_dir.mkdir(parents=True, exist_ok=True)
        self.memory_log_dir.mkdir(parents=True, exist_ok=True)


def get_config(workspace: str | Path | None = None) -> MemoryHubConfig:
    return MemoryHubConfig(workspace=workspace)
