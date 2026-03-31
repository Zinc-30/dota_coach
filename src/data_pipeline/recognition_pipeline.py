"""
S05 截图识别流水线：S03 ROI → 裁剪 → 快速图标匹配 → DraftState 字典
"""

from __future__ import annotations

import os
import tempfile
import time
from typing import Any, Dict, List, Optional

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None  # type: ignore
    np = None  # type: ignore

from .fast_icon_match import FastIconMatcher
from .roi_locator import ROILocator
from .steam_icon_cache import SteamIconCache

_matcher_singleton: Optional[FastIconMatcher] = None

# ---------------------------------------------------------------------------
# 颜色精校裁剪（Color-refine crop）
#
# 固定坐标作为"搜索框"，在框内用 HSV 饱和度检测彩色图标的精确边界。
# 灰色边框/背景 → 低饱和度；彩色图标内容 → 高饱和度。
# 如果检测到的彩色区域面积占搜索框 ≥ 15%，则用其精确边界裁图；
# 否则（如空槽黑色方块）原样返回全框裁剪。
# ---------------------------------------------------------------------------
_REFINE_SAT_THRESH  = 60   # HSV 饱和度阈值
_REFINE_VAL_THRESH  = 40   # HSV 明度阈值（排除纯黑）
_REFINE_MIN_RATIO   = 0.15 # 彩色像素最少占搜索框面积的比例
_REFINE_PAD         = 4    # 精确边界额外扩展像素（避免裁到图标边缘）


def _refine_crop(roi_bgr: "np.ndarray") -> "np.ndarray":
    """
    在给定 BGR 区域内找到最大连续彩色块，返回精确裁剪。
    若无显著彩色内容，返回原始区域。
    """
    if roi_bgr is None or roi_bgr.size == 0:
        return roi_bgr

    h, w = roi_bgr.shape[:2]
    total_pixels = h * w

    hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    color_mask = ((sat > _REFINE_SAT_THRESH) & (val > _REFINE_VAL_THRESH)).astype(np.uint8) * 255

    # 形态学：连接相邻彩色像素
    kernel = np.ones((5, 5), np.uint8)
    color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, kernel)

    color_pixels = int(np.sum(color_mask > 0))
    if color_pixels < total_pixels * _REFINE_MIN_RATIO:
        return roi_bgr  # 空槽/黑色方块，原样返回

    # 找最大连通彩色区域
    contours, _ = cv2.findContours(color_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return roi_bgr

    largest = max(contours, key=cv2.contourArea)
    bx, by, bw, bh = cv2.boundingRect(largest)

    # 加 padding，不超出原始区域
    bx = max(0, bx - _REFINE_PAD)
    by = max(0, by - _REFINE_PAD)
    bw = min(w - bx, bw + _REFINE_PAD * 2)
    bh = min(h - by, bh + _REFINE_PAD * 2)

    # 精确区域至少保留原始的 15%（防止过度裁剪）
    # 注: 第1行英雄池使用放大搜索框，实际图标可能仅占搜索框 20-25%
    if bw * bh < total_pixels * 0.15:
        return roi_bgr

    return roi_bgr[by : by + bh, bx : bx + bw]


def _project_root() -> str:
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _get_matcher() -> FastIconMatcher:
    """进程内复用 matcher，避免每次请求重建模板矩阵。"""
    global _matcher_singleton
    root = _project_root()
    if _matcher_singleton is None:
        icon_root = os.path.join(root, "data", "raw", "icon_cache")
        cache = SteamIconCache(icon_root)
        _matcher_singleton = FastIconMatcher(root, cache)
    return _matcher_singleton


def run_screenshot_recognition(image_bytes: bytes, match_mode: str, patch_version: str) -> Dict[str, Any]:
    """
    返回:
      { "success": bool, "slots": {...}, "available_abilities": [...], "diagnostics": {...}, "error"?: str }
    """
    if cv2 is None:
        return {
            "success": False,
            "error": "OpenCV not installed; cannot run recognition",
            "slots": {},
            "available_abilities": [],
            "diagnostics": {"warnings": ["opencv_missing"]},
        }

    matcher = _get_matcher()

    fd, tmp_path = tempfile.mkstemp(suffix=".png", prefix="dota_coach_")
    os.close(fd)
    try:
        with open(tmp_path, "wb") as f:
            f.write(image_bytes)

        t0 = time.perf_counter()
        locator = ROILocator()
        s03 = locator.locate_from_file(tmp_path)
        if not s03.success:
            diag = s03.diagnostics.to_dict() if s03.diagnostics else {}
            return {
                "success": False,
                "error": s03.diagnostics.error_message or "S03 ROI extraction failed",
                "slots": {},
                "available_abilities": [],
                "diagnostics": {
                    "s03": diag,
                    "processing_time_ms": int((time.perf_counter() - t0) * 1000),
                },
            }

        full = cv2.imread(tmp_path, cv2.IMREAD_COLOR)
        if full is None:
            return {
                "success": False,
                "error": "Could not decode image with OpenCV",
                "slots": {},
                "available_abilities": [],
                "diagnostics": {},
            }

        h, w = full.shape[:2]
        slots_out: Dict[str, Dict[str, Any]] = {}
        warnings: List[str] = []

        matcher.ensure_matrices()

        for slot in s03.slots:
            sk = slot.slot_key
            roi = slot.roi
            x0, y0 = roi["x"], roi["y"]
            rw, rh = roi["w"], roi["h"]
            if rw <= 2 or rh <= 2:
                warnings.append(f"skip_tiny_roi:{sk}")
                continue

            crop = full[y0 : y0 + rh, x0 : x0 + rw]
            if crop.size == 0:
                warnings.append(f"skip_empty_crop:{sk}")
                continue

            # 在搜索框内用颜色检测精确定位图标边界
            crop = _refine_crop(crop)

            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

            if sk.endswith("_hero") or sk.startswith("pool_hero") or sk.startswith("picked_slot"):
                et = "hero"
            else:
                et = "ability"

            mres = matcher.match_gray_roi(sk, gray, et)

            slots_out[sk] = {
                "entity_id": mres.entity_id,
                "confidence": mres.confidence,
                "needs_review": mres.needs_review,
                "raw": mres.raw_score_detail,
            }

        assembled = _assemble_draft_dict(slots_out, match_mode, patch_version)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        diag = {
            "anchor_confidence": s03.diagnostics.anchor_findings[0].confidence
            if s03.diagnostics and s03.diagnostics.anchor_findings
            else None,
            "roi_count": len(s03.slots),
            "warnings": warnings + (s03.diagnostics.warnings if s03.diagnostics else []),
            "processing_time_ms": elapsed_ms,
            "s03_profile": s03.diagnostics.profile.get("selected") if s03.diagnostics else None,
            "image_wh": [w, h],
        }

        return {
            "success": True,
            "slots": slots_out,
            "available_abilities": assembled["available_abilities"],
            "draft_extras": assembled,
            "diagnostics": diag,
        }
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _get_slot_entity(slots: Dict[str, Dict[str, Any]], key: str) -> Optional[str]:
    d = slots.get(key)
    if d and d.get("entity_id"):
        return d["entity_id"]
    return None


def _assemble_draft_dict(
    slots: Dict[str, Dict[str, Any]],
    match_mode: str,
    patch_version: str,
) -> Dict[str, Any]:
    """将 S03 slot_key 映射到 DraftState 字段。"""
    # --- 候选技能池 ---
    # 终极技能 (2行×6列) + 标准技能 (6行×6列) = 48个
    pool: List[str] = []
    for row in range(1, 3):
        for col in range(1, 7):
            pool.append(_get_slot_entity(slots, f"ultimate_{row}_{col}") or "")
    for row in range(1, 7):
        for col in range(1, 7):
            pool.append(_get_slot_entity(slots, f"std_ability_{row}_{col}") or "")
    # 旧 ability_pool_N 兜底（向后兼容）
    if all(e == "" for e in pool):
        for i in range(1, 17):
            pool.append(_get_slot_entity(slots, f"ability_pool_{i}") or "")
    while len(pool) < 48:
        pool.append("")

    # --- 玩家英雄（新: radiant/dire panel slots 优先；旧 picked_slot 兜底） ---
    heroes: Dict[str, Optional[str]] = {}
    confidence_by_slot: Dict[str, float] = {}
    needs_review_slots: List[str] = []

    teams = [("radiant", range(1, 6)), ("dire", range(1, 6))]
    for team, player_range in teams:
        for p in player_range:
            hero_sk = f"{team}_p{p}_hero"
            # 新 panel slot
            d = slots.get(hero_sk)
            entity_id = d.get("entity_id") if d else None
            heroes[hero_sk] = entity_id
            if d:
                confidence_by_slot[hero_sk] = float(d.get("confidence", 0.0))
                if d.get("needs_review"):
                    needs_review_slots.append(hero_sk)

    # 旧 picked_slot_* 兜底（保持向后兼容）
    for i in range(1, 11):
        key = f"picked_slot_{i}"
        d = slots.get(key)
        hk = f"player_{i}_hero"
        if d and hk not in heroes:
            heroes[hk] = d.get("entity_id")
            confidence_by_slot[hk] = float(d.get("confidence", 0.0))
            if d.get("needs_review"):
                needs_review_slots.append(hk)

    # --- 玩家已选技能 ---
    picked_abilities: Dict[str, List[Optional[str]]] = {}
    for team, player_range in teams:
        for p in player_range:
            pk = f"{team}_p{p}"
            abilities: List[Optional[str]] = []
            for ab in range(1, 5):
                sk = f"{team}_p{p}_ability_{ab}"
                d = slots.get(sk)
                entity_id = d.get("entity_id") if d else None
                abilities.append(entity_id)
                if d:
                    confidence_by_slot[sk] = float(d.get("confidence", 0.0))
                    if d.get("needs_review"):
                        needs_review_slots.append(sk)
            picked_abilities[pk] = abilities

    # candidate_pool confidence (ability pool slots: ultimate + std_ability)
    for row in range(1, 3):
        for col in range(1, 7):
            key = f"ultimate_{row}_{col}"
            d = slots.get(key)
            if d:
                confidence_by_slot[key] = float(d.get("confidence", 0.0))
                if d.get("needs_review"):
                    needs_review_slots.append(key)
    for row in range(1, 7):
        for col in range(1, 7):
            key = f"std_ability_{row}_{col}"
            d = slots.get(key)
            if d:
                confidence_by_slot[key] = float(d.get("confidence", 0.0))
                if d.get("needs_review"):
                    needs_review_slots.append(key)
    # 旧 ability_pool_N 兜底
    for i in range(1, 17):
        key = f"ability_pool_{i}"
        d = slots.get(key)
        ck = f"candidate_pool_{i}"
        if d:
            confidence_by_slot[ck] = float(d.get("confidence", 0.0))
            if d.get("needs_review"):
                needs_review_slots.append(ck)

    return {
        "match_mode": match_mode,
        "patch_version": patch_version,
        "player_slot": 3,
        "available_abilities": pool[:48],
        "picked_abilities": picked_abilities,
        "hero_by_player": heroes,
        "current_turn_player": 3,
        "confidence_by_slot": confidence_by_slot,
        "needs_review_slots": needs_review_slots,
    }
