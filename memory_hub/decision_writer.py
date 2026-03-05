# -*- coding: utf-8 -*-
"""
将单条决策写入 life/decisions/ 下的 JSON 文件，便于追溯与反哺。
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import MemoryHubConfig, get_config

logger = logging.getLogger(__name__)


def write_decision(
    decision: dict[str, Any],
    *,
    config: MemoryHubConfig | None = None,
    prefix: str = "dec",
) -> Path | None:
    """
    把一条决策写入 life/decisions/{prefix}_{timestamp}.json。
    decision 建议包含：reason, action, context, outcome 等。
    """
    config = config or get_config()
    config.ensure_dirs()
    ts = datetime.now(timezone.utc)
    safe = ts.strftime("%Y%m%d_%H%M%S")
    fname = f"{prefix}_{safe}.json"
    path = config.decisions_dir / fname
    payload = {
        "timestamp": ts.isoformat(),
        "decision": decision,
    }
    try:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("[DecisionWriter] 已写入 %s", path)
        return path
    except Exception as e:
        logger.warning("[DecisionWriter] 写入失败 %s: %s", path, e)
        return None


def write_decisions_from_extracted(extracted: dict[str, Any], *, config: MemoryHubConfig | None = None) -> int:
    """从 extracted 里取出 decisions 列表，逐条写入 JSON。返回成功写入条数。"""
    config = config or get_config()
    decisions = extracted.get("decisions") or extracted.get("decision_list") or []
    if not isinstance(decisions, list):
        decisions = [decisions] if decisions else []
    count = 0
    for i, d in enumerate(decisions[:50]):
        if isinstance(d, dict):
            write_decision(d, config=config, prefix=f"batch_{i}")
            count += 1
        elif isinstance(d, str):
            write_decision({"summary": d}, config=config, prefix=f"batch_{i}")
            count += 1
    return count
