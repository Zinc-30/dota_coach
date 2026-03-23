"""
S03 Anchor Registry (Resolution Mapping Strategy)

Defines resolution profiles and relative layout templates for:
- key regions (ability_pool, picked_area)
- slot grid generation rules

All coordinates are normalized percentages in [0, 1].
"""

from dataclasses import dataclass
from typing import Dict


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
class ResolutionProfile:
    """Resolution profile using mapping-table based anchor strategy."""

    key: str
    width: int
    height: int
    aspect_ratio: float
    regions: Dict[str, BBoxPct]
    slot_layouts: Dict[str, dict]


SUPPORTED_ASPECT = 16 / 9
ASPECT_TOLERANCE = 0.06


# Shared relative layout template.
# This can be tuned per resolution in future if needed.
_COMMON_REGIONS = {
    "ability_pool": BBoxPct(x=0.060, y=0.620, w=0.880, h=0.240),
    "picked_area": BBoxPct(x=0.050, y=0.185, w=0.900, h=0.360),
}

_COMMON_LAYOUTS = {
    "ability_pool": {
        "slot_prefix": "ability_pool",
        "rows": 2,
        "cols": 8,
        "start_x": 0.020,
        "start_y": 0.120,
        "cell_w": 0.095,
        "cell_h": 0.360,
        "gap_x": 0.020,
        "gap_y": 0.120,
    },
    "picked_area": {
        "slot_prefix": "picked_slot",
        "rows": 2,
        "cols": 5,
        "start_x": 0.020,
        "start_y": 0.080,
        "cell_w": 0.160,
        "cell_h": 0.410,
        "gap_x": 0.035,
        "gap_y": 0.080,
    },
}


RESOLUTION_PROFILES: Dict[str, ResolutionProfile] = {
    "1080p": ResolutionProfile(
        key="1080p",
        width=1920,
        height=1080,
        aspect_ratio=1920 / 1080,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
    ),
    "1440p": ResolutionProfile(
        key="1440p",
        width=2560,
        height=1440,
        aspect_ratio=2560 / 1440,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
    ),
    "4k": ResolutionProfile(
        key="4k",
        width=3840,
        height=2160,
        aspect_ratio=3840 / 2160,
        regions=_COMMON_REGIONS,
        slot_layouts=_COMMON_LAYOUTS,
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
