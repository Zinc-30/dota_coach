"""
S03 ROI Locator

Implements mapping-table based, resolution-agnostic anchor localization:
- Select profile from resolution mapping table (1080p/1440p/4k)
- Output key region bboxes (at least ability_pool, picked_area)
- Output slot ROI list (slot_key -> bbox/roi)
- Return structured diagnostics on every failure path
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import os
import struct
import time

from .anchor_registry import (
    BBoxPct,
    DirectSlot,
    RESOLUTION_PROFILES,
    ProfileSelectionError,
    select_profile,
)


class S03ErrorCode:
    """Structured error codes for S03 localization failures."""

    INVALID_IMAGE = "S03_INVALID_IMAGE"
    UNSUPPORTED_ASPECT_RATIO = "S03_UNSUPPORTED_ASPECT_RATIO"
    PROFILE_NOT_FOUND = "S03_PROFILE_NOT_FOUND"
    ANCHOR_NOT_FOUND = "S03_ANCHOR_NOT_FOUND"
    ANCHOR_LOW_CONFIDENCE = "S03_ANCHOR_LOW_CONFIDENCE"
    REGION_OUT_OF_BOUNDS = "S03_REGION_OUT_OF_BOUNDS"
    ROI_EMPTY = "S03_ROI_EMPTY"
    INTERNAL_ERROR = "S03_INTERNAL_ERROR"


@dataclass
class AnchorFinding:
    """Anchor detection finding item."""

    name: str
    confidence: float
    expected_bbox: Dict[str, float]
    detected_bbox: Optional[Dict[str, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "confidence": round(self.confidence, 6),
            "expected_bbox": self.expected_bbox,
            "detected_bbox": self.detected_bbox,
        }


@dataclass
class SlotROI:
    """Sliced slot descriptor."""

    slot_key: str
    region_key: str
    bbox: Dict[str, float]  # normalized pct
    roi: Dict[str, int]     # pixel bbox

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slot_key": self.slot_key,
            "region_key": self.region_key,
            "bbox": self.bbox,
            "roi": self.roi,
        }


@dataclass
class S03Diagnostics:
    """Structured diagnostics object for success/failure."""

    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    stage: Optional[str] = None
    input_meta: Dict[str, Any] = field(default_factory=dict)
    profile: Dict[str, Any] = field(default_factory=dict)
    anchor_findings: List[AnchorFinding] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    timings_ms: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "stage": self.stage,
            "input_meta": self.input_meta,
            "profile": self.profile,
            "anchor_findings": [item.to_dict() for item in self.anchor_findings],
            "warnings": self.warnings,
            "timings_ms": self.timings_ms,
        }


@dataclass
class ROIExtractionResult:
    """Top-level S03 output contract."""

    success: bool
    regions: Dict[str, Dict[str, float]]
    slots: List[SlotROI]
    diagnostics: S03Diagnostics

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "regions": self.regions,
            "slots": [slot.to_dict() for slot in self.slots],
            "diagnostics": self.diagnostics.to_dict(),
        }


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def _bbox_pct_to_dict(bbox: BBoxPct) -> Dict[str, float]:
    return {
        "x": round(_clamp01(bbox.x), 6),
        "y": round(_clamp01(bbox.y), 6),
        "w": round(_clamp01(bbox.w), 6),
        "h": round(_clamp01(bbox.h), 6),
    }


def _bbox_pct_to_pixels(bbox: Dict[str, float], width: int, height: int) -> Dict[str, int]:
    x = max(0, min(width, int(round(bbox["x"] * width))))
    y = max(0, min(height, int(round(bbox["y"] * height))))
    w = max(0, min(width - x, int(round(bbox["w"] * width))))
    h = max(0, min(height - y, int(round(bbox["h"] * height))))
    return {"x": x, "y": y, "w": w, "h": h}


def _is_valid_bbox_pct(bbox: Dict[str, float]) -> bool:
    x = bbox.get("x", -1)
    y = bbox.get("y", -1)
    w = bbox.get("w", -1)
    h = bbox.get("h", -1)

    if w <= 0 or h <= 0:
        return False
    if x < 0 or y < 0:
        return False
    if x + w > 1.000001 or y + h > 1.000001:
        return False
    return True


def _read_png_size(file_path: str) -> Optional[Tuple[int, int]]:
    with open(file_path, "rb") as f:
        header = f.read(24)
    if len(header) < 24:
        return None
    png_sig = b"\x89PNG\r\n\x1a\n"
    if not header.startswith(png_sig):
        return None
    width, height = struct.unpack(">II", header[16:24])
    return int(width), int(height)


def _read_jpeg_size(file_path: str) -> Optional[Tuple[int, int]]:
    sof_markers = {
        0xC0,
        0xC1,
        0xC2,
        0xC3,
        0xC5,
        0xC6,
        0xC7,
        0xC9,
        0xCA,
        0xCB,
        0xCD,
        0xCE,
        0xCF,
    }

    with open(file_path, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None

        while True:
            marker_start = f.read(1)
            if not marker_start:
                return None

            if marker_start != b"\xff":
                continue

            marker = f.read(1)
            while marker == b"\xff":
                marker = f.read(1)

            if not marker:
                return None

            marker_code = marker[0]
            if marker_code in (0xD8, 0xD9):
                continue
            if marker_code == 0xDA:
                return None

            segment_len_bytes = f.read(2)
            if len(segment_len_bytes) != 2:
                return None
            segment_len = struct.unpack(">H", segment_len_bytes)[0]
            if segment_len < 2:
                return None

            if marker_code in sof_markers:
                segment = f.read(segment_len - 2)
                if len(segment) < 5:
                    return None
                height = struct.unpack(">H", segment[1:3])[0]
                width = struct.unpack(">H", segment[3:5])[0]
                return int(width), int(height)

            f.seek(segment_len - 2, os.SEEK_CUR)


def _read_ppm_size(file_path: str) -> Optional[Tuple[int, int]]:
    tokens: List[bytes] = []
    with open(file_path, "rb") as f:
        while len(tokens) < 4:
            line = f.readline()
            if not line:
                break
            stripped = line.strip()
            if not stripped or stripped.startswith(b"#"):
                continue
            parts = stripped.split()
            for part in parts:
                if part.startswith(b"#"):
                    break
                tokens.append(part)
                if len(tokens) >= 4:
                    break

    if len(tokens) < 4:
        return None

    magic = tokens[0]
    if magic not in (b"P3", b"P6"):
        return None

    try:
        width = int(tokens[1])
        height = int(tokens[2])
    except ValueError:
        return None

    return width, height


def read_image_metadata(file_path: str) -> Dict[str, Any]:
    """
    Read image metadata with stdlib only.

    Supported formats:
    - PNG
    - JPEG/JPG
    - PPM (P3/P6)
    """
    if not os.path.exists(file_path) or not os.path.isfile(file_path):
        raise ValueError("input_file_not_found")

    ext = os.path.splitext(file_path)[1].lower()

    size = None
    image_format = "unknown"

    if ext == ".png":
        size = _read_png_size(file_path)
        image_format = "png"
    elif ext in (".jpg", ".jpeg"):
        size = _read_jpeg_size(file_path)
        image_format = "jpeg"
    elif ext == ".ppm":
        size = _read_ppm_size(file_path)
        image_format = "ppm"
    else:
        # Try all supported decoders as fallback.
        size = _read_png_size(file_path) or _read_jpeg_size(file_path) or _read_ppm_size(file_path)
        if size:
            image_format = "auto_detected"

    if not size:
        raise ValueError("unsupported_or_corrupted_image")

    width, height = size
    return {
        "width": int(width),
        "height": int(height),
        "channels": 3,
        "format": image_format,
        "file_size_bytes": os.path.getsize(file_path),
    }


class ROILocator:
    """S03 resolution-agnostic ROI locator based on profile mapping."""

    def __init__(self):
        self.supported_profiles = list(RESOLUTION_PROFILES.keys())

    def locate_from_file(self, file_path: str) -> ROIExtractionResult:
        """Locate regions/slots from image file metadata."""
        start = time.perf_counter()

        try:
            meta = read_image_metadata(file_path)
        except ValueError as exc:
            diagnostics = S03Diagnostics(
                success=False,
                error_code=S03ErrorCode.INVALID_IMAGE,
                error_message=str(exc),
                stage="input_decode",
                input_meta={"source_file": file_path},
                profile={"candidate_profiles": self.supported_profiles},
                warnings=[],
                timings_ms={"total": round((time.perf_counter() - start) * 1000, 3)},
            )
            return ROIExtractionResult(success=False, regions={}, slots=[], diagnostics=diagnostics)
        except Exception as exc:  # Defensive fallback.
            diagnostics = S03Diagnostics(
                success=False,
                error_code=S03ErrorCode.INTERNAL_ERROR,
                error_message=str(exc),
                stage="input_decode",
                input_meta={"source_file": file_path},
                profile={"candidate_profiles": self.supported_profiles},
                warnings=[],
                timings_ms={"total": round((time.perf_counter() - start) * 1000, 3)},
            )
            return ROIExtractionResult(success=False, regions={}, slots=[], diagnostics=diagnostics)

        result = self.locate_from_dimensions(meta["width"], meta["height"])
        result.diagnostics.input_meta.update(meta)
        result.diagnostics.input_meta["source_file"] = file_path
        total_ms = round((time.perf_counter() - start) * 1000, 3)
        result.diagnostics.timings_ms["total"] = total_ms
        return result

    def locate_from_dimensions(self, width: int, height: int) -> ROIExtractionResult:
        """Locate regions/slots from dimensions (used by tests and synthetic samples)."""
        start = time.perf_counter()

        diagnostics = S03Diagnostics(
            success=True,
            input_meta={"width": width, "height": height, "channels": 3},
            profile={"candidate_profiles": self.supported_profiles},
            warnings=[],
            timings_ms={},
        )

        try:
            profile = select_profile(width, height)
        except ProfileSelectionError as exc:
            reason = str(exc)
            error_code = (
                S03ErrorCode.UNSUPPORTED_ASPECT_RATIO
                if reason == "unsupported_aspect_ratio"
                else S03ErrorCode.PROFILE_NOT_FOUND
            )
            diagnostics.success = False
            diagnostics.error_code = error_code
            diagnostics.error_message = reason
            diagnostics.stage = "profile_select"
            diagnostics.timings_ms["total"] = round((time.perf_counter() - start) * 1000, 3)
            return ROIExtractionResult(success=False, regions={}, slots=[], diagnostics=diagnostics)

        diagnostics.profile.update(
            {
                "selected": profile.key,
                "reference_width": profile.width,
                "reference_height": profile.height,
            }
        )

        # Mapping-table strategy confidence: compare runtime dimensions to selected profile.
        w_scale = width / profile.width
        h_scale = height / profile.height
        scale_delta = abs(w_scale - h_scale)
        anchor_confidence = max(0.0, min(1.0, 1.0 - scale_delta))

        # Build anchor findings from available regions (may be empty if using direct slots only).
        anchor_findings = []
        for region_name in ("ability_pool", "picked_area"):
            if region_name in profile.regions:
                anchor_findings.append(
                    AnchorFinding(
                        name=f"{region_name}_anchor",
                        confidence=round(anchor_confidence, 6),
                        expected_bbox=_bbox_pct_to_dict(profile.regions[region_name]),
                        detected_bbox=_bbox_pct_to_dict(profile.regions[region_name]),
                    )
                )
        if not anchor_findings:
            anchor_findings.append(
                AnchorFinding(
                    name="profile_anchor",
                    confidence=round(anchor_confidence, 6),
                    expected_bbox={"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0},
                    detected_bbox={"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0},
                )
            )
        diagnostics.anchor_findings = anchor_findings

        if anchor_confidence < 0.85:
            diagnostics.warnings.append("profile_scale_mismatch")

        if anchor_confidence < 0.50:
            diagnostics.success = False
            diagnostics.error_code = S03ErrorCode.ANCHOR_LOW_CONFIDENCE
            diagnostics.error_message = "anchor confidence below threshold"
            diagnostics.stage = "anchor_localize"
            diagnostics.timings_ms["total"] = round((time.perf_counter() - start) * 1000, 3)
            return ROIExtractionResult(success=False, regions={}, slots=[], diagnostics=diagnostics)

        # Build key region bboxes.
        regions: Dict[str, Dict[str, float]] = {}
        for region_key, region_bbox in profile.regions.items():
            as_dict = _bbox_pct_to_dict(region_bbox)
            if not _is_valid_bbox_pct(as_dict):
                diagnostics.success = False
                diagnostics.error_code = S03ErrorCode.REGION_OUT_OF_BOUNDS
                diagnostics.error_message = f"invalid region bbox: {region_key}"
                diagnostics.stage = "region_project"
                diagnostics.timings_ms["total"] = round((time.perf_counter() - start) * 1000, 3)
                return ROIExtractionResult(success=False, regions={}, slots=[], diagnostics=diagnostics)
            regions[region_key] = as_dict

        slots: List[SlotROI] = []
        for region_key, layout in profile.slot_layouts.items():
            region_bbox = regions.get(region_key)
            if not region_bbox:
                continue
            region_slots = self._generate_slots(region_key, region_bbox, layout, width, height)
            slots.extend(region_slots)

        # Process absolute direct slots (player panels, etc.)
        for direct_slot in profile.direct_slots:
            bbox_dict = _bbox_pct_to_dict(direct_slot.bbox)
            if not _is_valid_bbox_pct(bbox_dict):
                diagnostics.warnings.append(f"invalid_direct_slot:{direct_slot.slot_key}")
                continue
            roi_pixels = _bbox_pct_to_pixels(bbox_dict, width, height)
            if roi_pixels["w"] <= 0 or roi_pixels["h"] <= 0:
                diagnostics.warnings.append(f"empty_direct_slot:{direct_slot.slot_key}")
                continue
            slots.append(
                SlotROI(
                    slot_key=direct_slot.slot_key,
                    region_key=direct_slot.region_key,
                    bbox=bbox_dict,
                    roi=roi_pixels,
                )
            )

        if not slots:
            diagnostics.success = False
            diagnostics.error_code = S03ErrorCode.ROI_EMPTY
            diagnostics.error_message = "no slot generated"
            diagnostics.stage = "roi_slice"
            diagnostics.timings_ms["total"] = round((time.perf_counter() - start) * 1000, 3)
            return ROIExtractionResult(success=False, regions=regions, slots=[], diagnostics=diagnostics)

        diagnostics.stage = "completed"
        diagnostics.timings_ms["total"] = round((time.perf_counter() - start) * 1000, 3)

        return ROIExtractionResult(
            success=True,
            regions=regions,
            slots=slots,
            diagnostics=diagnostics,
        )

    def _generate_slots(
        self,
        region_key: str,
        region_bbox: Dict[str, float],
        layout: Dict[str, Any],
        width: int,
        height: int,
    ) -> List[SlotROI]:
        rows = int(layout.get("rows", 0))
        cols = int(layout.get("cols", 0))
        prefix = str(layout.get("slot_prefix", region_key))

        if rows <= 0 or cols <= 0:
            return []

        start_x = float(layout.get("start_x", 0.0))
        start_y = float(layout.get("start_y", 0.0))
        cell_w = float(layout.get("cell_w", 0.0))
        cell_h = float(layout.get("cell_h", 0.0))
        gap_x = float(layout.get("gap_x", 0.0))
        gap_y = float(layout.get("gap_y", 0.0))

        slots: List[SlotROI] = []
        index = 1
        for row in range(rows):
            for col in range(cols):
                local_x = start_x + col * (cell_w + gap_x)
                local_y = start_y + row * (cell_h + gap_y)

                slot_bbox = {
                    "x": round(region_bbox["x"] + local_x * region_bbox["w"], 6),
                    "y": round(region_bbox["y"] + local_y * region_bbox["h"], 6),
                    "w": round(cell_w * region_bbox["w"], 6),
                    "h": round(cell_h * region_bbox["h"], 6),
                }

                if not _is_valid_bbox_pct(slot_bbox):
                    continue

                roi_pixels = _bbox_pct_to_pixels(slot_bbox, width, height)
                if roi_pixels["w"] <= 0 or roi_pixels["h"] <= 0:
                    continue

                slots.append(
                    SlotROI(
                        slot_key=f"{prefix}_{index}",
                        region_key=region_key,
                        bbox=slot_bbox,
                        roi=roi_pixels,
                    )
                )
                index += 1

        return slots
