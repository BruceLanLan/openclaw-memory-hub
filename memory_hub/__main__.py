# -*- coding: utf-8 -*-
"""
CLI: 在仓库根目录执行
  python -m memory_hub                    # 执行检查点
  python -m memory_hub status             # 健康检查
  python -m memory_hub --no-openclaw --context-file ./memory/2025-03-05.md
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from .checkpoint import run_checkpoint, get_status, get_context_for_agent
from .config import get_config

logging.basicConfig(level=logging.INFO, format="%(message)s")


def _cmd_checkpoint(args: argparse.Namespace) -> None:
    config = get_config(workspace=args.workspace) if args.workspace else get_config()
    context = args.context_file if args.context_file else None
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


def _cmd_status(args: argparse.Namespace) -> None:
    config = get_config(workspace=args.workspace) if args.workspace else get_config()
    s = get_status(config=config)
    if getattr(args, "json", False):
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return
    print("OpenClaw 智能记忆中枢 - 状态")
    print("-" * 40)
    print(f"工作目录:     {s['workspace']}")
    print(f"MEMORY 大小:  {s['memory_size_chars']} 字符")
    print(f"检查点数量:   {s['memory_sections']}")
    print(f"最近检查点:   {s['last_checkpoint'] or '-'}")
    print(f"决策条数:     {s['decisions_count']}")
    print(f"TASK_QUEUE:   {'存在' if s['task_queue_exists'] else '不存在'}")
    print(f"归档目录:     {s['archives_dir']}")


def _cmd_context(args: argparse.Namespace) -> None:
    config = get_config(workspace=args.workspace) if args.workspace else get_config()
    max_chars = getattr(args, "max_chars", None) or getattr(config, "context_max_chars", 2500)
    ctx = get_context_for_agent(max_chars=max_chars, config=config)
    print(ctx)


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenClaw 智能记忆中枢")
    parser.add_argument("--workspace", type=Path, help="覆盖工作目录")
    parser.add_argument("--no-openclaw", action="store_true", help="不使用 OpenClaw，仅本地兜底（默认执行检查点时有效）")
    parser.add_argument("--context-file", type=Path, help="从该文件读取对话上下文（默认执行检查点时有效）")
    sub = parser.add_subparsers(dest="command", help="子命令")

    p_checkpoint = sub.add_parser("checkpoint", help="执行检查点（默认）")
    p_checkpoint.add_argument("--no-openclaw", action="store_true", help="不使用 OpenClaw，仅本地兜底")
    p_checkpoint.add_argument("--context-file", type=Path, help="从该文件读取对话上下文")
    p_checkpoint.set_defaults(func=_cmd_checkpoint)

    p_status = sub.add_parser("status", help="健康检查 / 状态")
    p_status.add_argument("--json", action="store_true", help="输出 JSON")
    p_status.set_defaults(func=_cmd_status)

    p_context = sub.add_parser("context", help="输出省 token 的上下文（供 Agent 注入）")
    p_context.add_argument("--max-chars", type=int, default=None, help="最大字符数，默认 2500")
    p_context.set_defaults(func=_cmd_context)

    args = parser.parse_args()
    if args.command is None:
        args.command = "checkpoint"
        args.func = _cmd_checkpoint
    if args.command == "checkpoint":
        _cmd_checkpoint(args)
    elif args.command == "context":
        _cmd_context(args)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
