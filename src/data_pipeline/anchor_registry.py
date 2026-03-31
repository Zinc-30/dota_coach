"""
S03 Anchor Registry (Resolution Mapping Strategy)

Defines resolution profiles and relative layout templates for:
- key regions (ability_pool, picked_area)
- slot grid generation rules
- direct player panel slots (absolute normalized positions)

All coordinates are normalized percentages in [0, 1].
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class BBoxPct:
    """Normalized bounding box in [0, 1]."""

    x: float
    y: float
    w: float
    h: float

    def to_dict(self) -> Dict[str, float]:
        return {
            "x": round(self.x, 6),
            "y": round(self.y, 6),
            "w": round(self.w, 6),
            "h": round(self.h, 6),
        }


@dataclass
class DirectSlot:
    """A slot with absolute normalized position (not grid-relative)."""

    slot_key: str
    region_key: str
    bbox: BBoxPct


@dataclass
class ResolutionProfile:
    """Resolution profile using mapping-table based anchor strategy."""

    key: str
    width: int
    height: int
    aspect_ratio: float
    regions: Dict[str, BBoxPct]
    slot_layouts: Dict[str, dict]
    direct_slots: List[DirectSlot] = field(default_factory=list)


SUPPORTED_ASPECT = 16 / 9
ASPECT_TOLERANCE = 0.06


# ---------------------------------------------------------------------------
# Legacy regions kept for diagnostics only; slot generation moved to
# direct slots below.
# ---------------------------------------------------------------------------
_COMMON_REGIONS: Dict[str, BBoxPct] = {}
_COMMON_LAYOUTS: Dict[str, dict] = {}


# ---------------------------------------------------------------------------
# Player panel direct slots (absolute normalized positions).
# Calibrated from 4K (3840×2160) screenshot; percentages are identical for
# all 16:9 resolutions.
#
# Layout (4K pixel reference):
#   Radiant (left) hero area:  x=281, w=156
#   Radiant ability slots x:   438 / 558 / 678 / 798 (each 108 px wide)
#   Dire (right) hero area:    x=3402, w=158
#   Dire ability slots x:      2940 / 3054 / 3174 / 3294 (each 108 px wide)
#
#   Panel y_start (5 players): 293 / 629 / 965 / 1301 / 1637
#   Panel height:              304 px
#   Ability slot y in panel:   +181 px from panel top, h=108 px
# ---------------------------------------------------------------------------

def _build_player_direct_slots() -> List[DirectSlot]:
    W, H = 3840, 2160  # reference resolution

    # y-start of each player panel (5 players per team)
    panel_y_starts = [293, 629, 965, 1301, 1637]
    panel_h = 304

    # Radiant (left side)
    r_hero_x, r_hero_w = 281, 156
    r_ability_x = [438, 558, 678, 798]

    # Dire (right side)
    d_hero_x, d_hero_w = 3402, 158
    d_ability_x = [2940, 3054, 3174, 3294]

    ability_w = 108
    ability_h = 108
    ability_y_offset = 181  # from panel top

    slots: List[DirectSlot] = []
    for pi, py in enumerate(panel_y_starts):
        p = pi + 1

        # Radiant hero
        slots.append(DirectSlot(
            slot_key=f"radiant_p{p}_hero",
            region_key="radiant_players",
            bbox=BBoxPct(x=r_hero_x/W, y=py/H, w=r_hero_w/W, h=panel_h/H),
        ))
        # Radiant 4 ability slots
        ay = py + ability_y_offset
        for si, ax in enumerate(r_ability_x):
            slots.append(DirectSlot(
                slot_key=f"radiant_p{p}_ability_{si + 1}",
                region_key="radiant_players",
                bbox=BBoxPct(x=ax/W, y=ay/H, w=ability_w/W, h=ability_h/H),
            ))

        # Dire hero
        slots.append(DirectSlot(
            slot_key=f"dire_p{p}_hero",
            region_key="dire_players",
            bbox=BBoxPct(x=d_hero_x/W, y=py/H, w=d_hero_w/W, h=panel_h/H),
        ))
        # Dire 4 ability slots
        for si, ax in enumerate(d_ability_x):
            slots.append(DirectSlot(
                slot_key=f"dire_p{p}_ability_{si + 1}",
                region_key="dire_players",
                bbox=BBoxPct(x=ax/W, y=ay/H, w=ability_w/W, h=ability_h/H),
            ))

    return slots


_PLAYER_DIRECT_SLOTS: List[DirectSlot] = _build_player_direct_slots()


# ---------------------------------------------------------------------------
# Central ability pool direct slots (auto-calibrated from color detection).
# 4K (3840×2160) reference; percentages identical for all 16:9 resolutions.
#
# Layout:
#   ult_pool       – 2 rows × 6 cols ultimate abilities
#   std_pool       – 6 rows × 6 cols standard abilities
#   pool_heroes_left  – 6 hero portraits (left of std pool, one per row)
#   pool_heroes_right – 6 hero portraits (right of std pool, one per row)
# ---------------------------------------------------------------------------

def _build_center_pool_slots() -> List[DirectSlot]:
    return [
        # ----- 终极技能第1行 -----
        DirectSlot('ultimate_1_1', 'ult_pool', BBoxPct(0.358073, 0.151389, 0.033854, 0.059722)),
        DirectSlot('ultimate_1_2', 'ult_pool', BBoxPct(0.408333, 0.151389, 0.033594, 0.059259)),
        DirectSlot('ultimate_1_3', 'ult_pool', BBoxPct(0.457292, 0.150926, 0.033333, 0.061111)),
        DirectSlot('ultimate_1_4', 'ult_pool', BBoxPct(0.509115, 0.150926, 0.033073, 0.060185)),
        DirectSlot('ultimate_1_5', 'ult_pool', BBoxPct(0.559115, 0.150926, 0.033854, 0.060648)),
        DirectSlot('ultimate_1_6', 'ult_pool', BBoxPct(0.609635, 0.158796, 0.033333, 0.052315)),
        # ----- 终极技能第2行 -----
        DirectSlot('ultimate_2_1', 'ult_pool', BBoxPct(0.359375, 0.240741, 0.034115, 0.057407)),
        DirectSlot('ultimate_2_2', 'ult_pool', BBoxPct(0.410677, 0.242593, 0.032552, 0.057407)),
        DirectSlot('ultimate_2_3', 'ult_pool', BBoxPct(0.458333, 0.239815, 0.033594, 0.059722)),
        DirectSlot('ultimate_2_4', 'ult_pool', BBoxPct(0.508854, 0.24213,  0.032552, 0.057407)),
        DirectSlot('ultimate_2_5', 'ult_pool', BBoxPct(0.557813, 0.24213,  0.032813, 0.05787 )),
        DirectSlot('ultimate_2_6', 'ult_pool', BBoxPct(0.606771, 0.24213,  0.033333, 0.057407)),
        # ----- 标准技能第1行（英雄+6技能+英雄） -----
        # pool_hero row-1: 使用放大搜索框，依赖 _refine_crop 精修定位
        DirectSlot('pool_hero_left_1',  'pool_heroes_left',  BBoxPct(0.314656, 0.308667, 0.060010, 0.089148)),
        DirectSlot('std_ability_1_1',   'std_pool',          BBoxPct(0.371354, 0.308796, 0.03724,  0.052315)),
        DirectSlot('std_ability_1_2',   'std_pool',          BBoxPct(0.417969, 0.315741, 0.030469, 0.04537 )),
        DirectSlot('std_ability_1_3',   'std_pool',          BBoxPct(0.458594, 0.315741, 0.029948, 0.04537 )),
        DirectSlot('std_ability_1_4',   'std_pool',          BBoxPct(0.51276,  0.316204, 0.029687, 0.044907)),
        DirectSlot('std_ability_1_5',   'std_pool',          BBoxPct(0.552865, 0.316204, 0.030208, 0.044907)),
        DirectSlot('std_ability_1_6',   'std_pool',          BBoxPct(0.59349,  0.318981, 0.028125, 0.04213 )),
        DirectSlot('pool_hero_right_1', 'pool_heroes_right', BBoxPct(0.628979, 0.285981, 0.063000, 0.112000)),
        # ----- 标准技能第2行 -----
        DirectSlot('pool_hero_left_2',  'pool_heroes_left',  BBoxPct(0.31875,  0.375926, 0.033333, 0.049537)),
        DirectSlot('std_ability_2_1',   'std_pool',          BBoxPct(0.373958, 0.376389, 0.032031, 0.047222)),
        DirectSlot('std_ability_2_2',   'std_pool',          BBoxPct(0.415885, 0.376389, 0.03125,  0.046759)),
        DirectSlot('std_ability_2_3',   'std_pool',          BBoxPct(0.457552, 0.375926, 0.030729, 0.047685)),
        DirectSlot('std_ability_2_4',   'std_pool',          BBoxPct(0.51276,  0.375926, 0.03099,  0.047685)),
        DirectSlot('std_ability_2_5',   'std_pool',          BBoxPct(0.553906, 0.376389, 0.03125,  0.047222)),
        DirectSlot('std_ability_2_6',   'std_pool',          BBoxPct(0.595052, 0.376389, 0.032292, 0.047222)),
        DirectSlot('pool_hero_right_2', 'pool_heroes_right', BBoxPct(0.648958, 0.375463, 0.034635, 0.05    )),
        # ----- 标准技能第3行 -----
        DirectSlot('pool_hero_left_3',  'pool_heroes_left',  BBoxPct(0.3125,   0.439815, 0.034375, 0.051389)),
        DirectSlot('std_ability_3_1',   'std_pool',          BBoxPct(0.370573, 0.440278, 0.032552, 0.049537)),
        DirectSlot('std_ability_3_2',   'std_pool',          BBoxPct(0.413281, 0.439815, 0.032292, 0.05    )),
        DirectSlot('std_ability_3_3',   'std_pool',          BBoxPct(0.45651,  0.440278, 0.03151,  0.049074)),
        DirectSlot('std_ability_3_4',   'std_pool',          BBoxPct(0.513542, 0.440278, 0.03125,  0.049074)),
        DirectSlot('std_ability_3_5',   'std_pool',          BBoxPct(0.555469, 0.439815, 0.031771, 0.049537)),
        DirectSlot('std_ability_3_6',   'std_pool',          BBoxPct(0.597917, 0.439815, 0.032813, 0.05    )),
        DirectSlot('pool_hero_right_3', 'pool_heroes_right', BBoxPct(0.654167, 0.439815, 0.034375, 0.051852)),
        # ----- 标准技能第4行 -----
        DirectSlot('pool_hero_left_4',  'pool_heroes_left',  BBoxPct(0.304948, 0.54537,  0.036198, 0.052778)),
        DirectSlot('std_ability_4_1',   'std_pool',          BBoxPct(0.364583, 0.546759, 0.034375, 0.053241)),
        DirectSlot('std_ability_4_2',   'std_pool',          BBoxPct(0.4125,   0.546759, 0.030469, 0.050926)),
        DirectSlot('std_ability_4_3',   'std_pool',          BBoxPct(0.45651,  0.546759, 0.029427, 0.050926)),
        DirectSlot('std_ability_4_4',   'std_pool',          BBoxPct(0.514062, 0.546296, 0.032552, 0.053704)),
        DirectSlot('std_ability_4_5',   'std_pool',          BBoxPct(0.558333, 0.546759, 0.033333, 0.053241)),
        DirectSlot('std_ability_4_6',   'std_pool',          BBoxPct(0.605208, 0.546296, 0.03151,  0.053704)),
        DirectSlot('pool_hero_right_4', 'pool_heroes_right', BBoxPct(0.660156, 0.54537,  0.03724,  0.056481)),
        # ----- 标准技能第5行 -----
        DirectSlot('pool_hero_left_5',  'pool_heroes_left',  BBoxPct(0.298958, 0.618981, 0.036979, 0.059722)),
        DirectSlot('std_ability_5_1',   'std_pool',          BBoxPct(0.3625,   0.62037,  0.032813, 0.052778)),
        DirectSlot('std_ability_5_2',   'std_pool',          BBoxPct(0.407813, 0.62037,  0.033073, 0.056019)),
        DirectSlot('std_ability_5_3',   'std_pool',          BBoxPct(0.453125, 0.62037,  0.033594, 0.056019)),
        DirectSlot('std_ability_5_4',   'std_pool',          BBoxPct(0.514583, 0.62037,  0.030729, 0.056481)),
        DirectSlot('std_ability_5_5',   'std_pool',          BBoxPct(0.559896, 0.62037,  0.034375, 0.056481)),
        DirectSlot('std_ability_5_6',   'std_pool',          BBoxPct(0.605469, 0.619907, 0.035417, 0.056944)),
        DirectSlot('pool_hero_right_5', 'pool_heroes_right', BBoxPct(0.665365, 0.618981, 0.036719, 0.059259)),
        # ----- 标准技能第6行 -----
        DirectSlot('pool_hero_left_6',  'pool_heroes_left',  BBoxPct(0.291406, 0.697222, 0.039844, 0.062963)),
        DirectSlot('std_ability_6_1',   'std_pool',          BBoxPct(0.356771, 0.698148, 0.035677, 0.059722)),
        DirectSlot('std_ability_6_2',   'std_pool',          BBoxPct(0.404427, 0.698611, 0.034896, 0.059259)),
        DirectSlot('std_ability_6_3',   'std_pool',          BBoxPct(0.451823, 0.698611, 0.034375, 0.059259)),
        DirectSlot('std_ability_6_4',   'std_pool',          BBoxPct(0.515365, 0.698148, 0.034375, 0.059722)),
        DirectSlot('std_ability_6_5',   'std_pool',          BBoxPct(0.561979, 0.699074, 0.035156, 0.059259)),
        DirectSlot('std_ability_6_6',   'std_pool',          BBoxPct(0.608854, 0.698611, 0.035677, 0.059259)),
        DirectSlot('pool_hero_right_6', 'pool_heroes_right', BBoxPct(0.669792, 0.695833, 0.033333, 0.064352)),
    ]


_CENTER_POOL_SLOTS: List[DirectSlot] = _build_center_pool_slots()

_ALL_DIRECT_SLOTS: List[DirectSlot] = _PLAYER_DIRECT_SLOTS + _CENTER_POOL_SLOTS


RESOLUTION_PROFILES: Dict[str, ResolutionProfile] = {
    "1080p": ResolutionProfile(
        key="1080p",
        width=1920,
        height=1080,
        aspect_ratio=1920 / 1080,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
        direct_slots=_ALL_DIRECT_SLOTS,
    ),
    "1440p": ResolutionProfile(
        key="1440p",
        width=2560,
        height=1440,
        aspect_ratio=2560 / 1440,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
        direct_slots=_ALL_DIRECT_SLOTS,
    ),
    "4k": ResolutionProfile(
        key="4k",
        width=3840,
        height=2160,
        aspect_ratio=3840 / 2160,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
        direct_slots=_ALL_DIRECT_SLOTS,
    ),
}


class ProfileSelectionError(ValueError):
    """Raised when no supported resolution profile can be selected."""



def _dimension_distance(width: int, height: int, profile: ResolutionProfile) -> float:
    """Normalized distance against a profile dimensions."""
    w_delta = abs(width - profile.width) / max(profile.width, 1)
    h_delta = abs(height - profile.height) / max(profile.height, 1)
    return w_delta + h_delta



def select_profile(width: int, height: int) -> ResolutionProfile:
    """
    Select nearest profile by dimensions under supported aspect ratio.

    Raises:
        ProfileSelectionError: if aspect ratio is not supported.
    """
    if width <= 0 or height <= 0:
        raise ProfileSelectionError("invalid_dimensions")

    aspect = width / height
    if abs(aspect - SUPPORTED_ASPECT) > ASPECT_TOLERANCE:
        raise ProfileSelectionError("unsupported_aspect_ratio")

    best_key = None
    best_dist = None
    for key, profile in RESOLUTION_PROFILES.items():
        dist = _dimension_distance(width, height, profile)
        if best_dist is None or dist < best_dist:
            best_dist = dist
            best_key = key

    if best_key is None:
        raise ProfileSelectionError("profile_not_found")

    return RESOLUTION_PROFILES[best_key]
