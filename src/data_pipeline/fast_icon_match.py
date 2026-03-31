"""
基于归一化灰度图（32×32）余弦相似度的快速图标匹配。
对全量技能实体过大会很慢，故支持 ability 列表截断（环境变量配置）。
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .match_types import ConfidenceLevel, IconMatchResult
from .steam_icon_cache import SteamIconCache

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore


def _norm_flat(gray: np.ndarray, size: int = 32) -> np.ndarray:
    if cv2 is None:
        raise RuntimeError("OpenCV (cv2) is required for icon matching")
    small = cv2.resize(gray, (size, size))
    x = small.astype(np.float32) / 255.0
    x = (x - x.mean()) / (x.std() + 1e-6)
    v = x.flatten()
    n = np.linalg.norm(v)
    return v / (n + 1e-6)


def _load_entities_json(project_root: str) -> List[Dict[str, Any]]:
    import json

    path = os.path.join(project_root, "data", "processed", "standardized_entities.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class FastIconMatcher:
    """
    - hero：全量英雄模板匹配（数量 ~127）
    - ability：取排序后的前 N 个技能实体（默认 800，可用 DOTA_COACH_ABILITY_MATCH_LIMIT 调整）
    """

    def __init__(self, project_root: str, icon_cache: SteamIconCache):
        self.project_root = project_root
        self.cache = icon_cache
        self._entities = _load_entities_json(project_root)
        self._ability_limit = int(os.environ.get("DOTA_COACH_ABILITY_MATCH_LIMIT", "800"))
        hero_ids = [e["entity_id"] for e in self._entities if e.get("entity_type") == "hero"]
        ab_ids = sorted(
            [e["entity_id"] for e in self._entities if e.get("entity_type") == "ability"]
        )[: self._ability_limit]
        self._hero_ids = hero_ids
        self._ability_ids = ab_ids
        self._hero_matrix: Optional[np.ndarray] = None
        self._ability_matrix: Optional[np.ndarray] = None
        self._hero_ids_resolved: List[str] = []
        self._ability_ids_resolved: List[str] = []

    def _build_matrix(self, ids: Sequence[str], entity_type: str) -> Tuple[np.ndarray, List[str]]:
        rows: List[np.ndarray] = []
        resolved: List[str] = []
        for eid in ids:
            if not self.cache.ensure_png(eid, entity_type):
                continue
            path = self.cache.file_path(eid, entity_type)
            if cv2 is None:
                continue
            g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
            if g is None:
                continue
            v = _norm_flat(g)
            rows.append(v)
            resolved.append(eid)
        if not rows:
            return np.zeros((0, 32 * 32), dtype=np.float32), []
        return np.stack(rows, axis=0), resolved

    def ensure_matrices(self) -> None:
        if self._hero_matrix is None:
            self._hero_matrix, self._hero_ids_resolved = self._build_matrix(self._hero_ids, "hero")
        if self._ability_matrix is None:
            self._ability_matrix, self._ability_ids_resolved = self._build_matrix(
                self._ability_ids, "ability"
            )

    def match_gray_roi(self, slot_key: str, gray_roi: np.ndarray, entity_type: str) -> IconMatchResult:
        """对单张 ROI 灰度图匹配 entity_type（hero / ability）。"""
        if cv2 is None:
            return IconMatchResult(
                slot_id=slot_key,
                entity_id=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.UNKNOWN,
                needs_review=True,
                raw_score_detail={"error": "no_cv2"},
            )

        self.ensure_matrices()
        v = _norm_flat(gray_roi)

        if entity_type == "hero":
            M, ids = self._hero_matrix, self._hero_ids_resolved
        else:
            M, ids = self._ability_matrix, self._ability_ids_resolved

        if M is None or M.shape[0] == 0:
            return IconMatchResult(
                slot_id=slot_key,
                entity_id=None,
                confidence=0.0,
                confidence_level=ConfidenceLevel.UNKNOWN,
                needs_review=True,
                raw_score_detail={"error": "empty_templates"},
            )

        scores = M @ v
        order = np.argsort(-scores)
        i0 = int(order[0])
        top1 = float(scores[i0])
        top2 = float(scores[order[1]]) if len(order) > 1 else 0.0
        gap = top1 - top2
        eid = ids[i0]

        threshold = float(os.environ.get("DOTA_COACH_MATCH_THRESHOLD", "0.35"))
        gap_min = float(os.environ.get("DOTA_COACH_MATCH_GAP_MIN", "0.02"))
        empty_threshold = float(os.environ.get("DOTA_COACH_EMPTY_THRESHOLD", "0.20"))

        # 极低分数视为空槽：没有有效图标内容
        if top1 < empty_threshold:
            return IconMatchResult(
                slot_id=slot_key,
                entity_id=None,
                confidence=top1,
                confidence_level=ConfidenceLevel.UNKNOWN,
                needs_review=False,
                raw_score_detail={"top1": top1, "top2": top2, "gap": gap, "empty_slot": True},
            )

        needs_review = top1 < threshold or gap < gap_min
        if top1 >= 0.55:
            level = ConfidenceLevel.HIGH
        elif top1 >= 0.4:
            level = ConfidenceLevel.MEDIUM
        elif top1 >= 0.25:
            level = ConfidenceLevel.LOW
        else:
            level = ConfidenceLevel.UNKNOWN
            needs_review = True

        return IconMatchResult(
            slot_id=slot_key,
            entity_id=eid,
            confidence=top1,
            confidence_level=level,
            needs_review=needs_review,
            raw_score_detail={"top1": top1, "top2": top2, "gap": gap},
        )
