#!/usr/bin/env bash
# OpenClaw 智能记忆中枢 - 定时检查点脚本
# 建议 cron 每 6 小时: 0 */6 * * * /path/to/openclaw-memory-hub/scripts/checkpoint_memory_llm.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
WORKSPACE="${OPENCLAW_WORKSPACE:-${MEMORY_HUB_WORKSPACE:-$REPO_ROOT/.memory_hub}}"

export OPENCLAW_WORKSPACE="$WORKSPACE"
cd "$REPO_ROOT"
python3 -m memory_hub
