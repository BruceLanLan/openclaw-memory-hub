# -*- coding: utf-8 -*-
"""
CLI: 在仓库根目录执行
  python -m memory_hub
  python -m memory_hub --no-openclaw --context-file ./memory/2025-03-05.md
"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .checkpoint import run_checkpoint
from .config import get_config

logging.basicConfig(level=logging.INFO, format="%(message)s")


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenClaw 智能记忆中枢 - 执行检查点")
    parser.add_argument("--no-openclaw", action="store_true", help="不使用 OpenClaw，仅本地兜底提取")
    parser.add_argument("--context-file", type=Path, help="从该文件读取对话上下文而非 memory/今日.md")
    parser.add_argument("--workspace", type=Path, help="覆盖工作目录 (默认 .memory_hub 或 OPENCLAW_WORKSPACE)")
    args = parser.parse_args()
    config = get_config(workspace=args.workspace) if args.workspace else get_config()
    context = None
    if args.context_file:
        context = args.context_file
    out = run_checkpoint(
        context=context,
        config=config,
        use_openclaw=not args.no_openclaw,
        append_memory=True,
        write_decisions=True,
    )
    if out.get("melted"):
        print("[记忆中枢] 数据为空已熔断，未写入 MEMORY")
    else:
        print("[记忆中枢] 检查点完成，MEMORY.md 已更新")


if __name__ == "__main__":
    main()
