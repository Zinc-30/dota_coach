"""
S05 Recognition API - POST /api/v1/recognition/screenshot
"""
import base64
import hashlib
import os
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

# Add src to path for data pipeline access
project_root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(project_root / "src"))

try:
    from data_pipeline.recognition_pipeline import run_screenshot_recognition
except ImportError:
    run_screenshot_recognition = None  # type: ignore[misc, assignment]


# ============================================================================
# Pydantic Models
# ============================================================================


class RecognitionRequest(BaseModel):
    image_base64: str
    match_mode: Optional[str] = "ability_draft"
    patch_version: Optional[str] = "7.36"


class DraftState(BaseModel):
    match_mode: str
    patch_version: str
    player_slot: int
    available_abilities: list
    picked_abilities: dict = {}
    picked_by_player: dict = {}
    hero_by_player: dict
    current_turn_player: int
    confidence_by_slot: dict
    needs_review_slots: list


class RecognitionDiagnostics(BaseModel):
    anchor_confidence: Optional[float] = None
    roi_count: Optional[int] = None
    warnings: list = []
    processing_time_ms: Optional[int] = None


class RecognitionResponse(BaseModel):
    success: bool
    draft_state: Optional[DraftState] = None
    diagnostics: Optional[RecognitionDiagnostics] = None
    error: Optional[str] = None
    recognition_id: Optional[str] = None


router = APIRouter()


# ============================================================================
# API Endpoints
# ============================================================================


@router.post("/recognition/screenshot", response_model=RecognitionResponse)
async def recognize_screenshot(request: RecognitionRequest) -> RecognitionResponse:
    """
    S05: 截图 → S03 ROI → 图标匹配 → DraftState
    """
    try:
        if not request.image_base64:
            return RecognitionResponse(success=False, error="image_base64 is required")

        try:
            image_bytes = base64.b64decode(request.image_base64)
        except Exception as e:
            return RecognitionResponse(success=False, error=f"Invalid base64 encoding: {str(e)}")

        if run_screenshot_recognition is None:
            return RecognitionResponse(
                success=False,
                error="Recognition pipeline failed to load (check src/data_pipeline imports)",
            )

        raw = run_screenshot_recognition(
            image_bytes,
            request.match_mode or "ability_draft",
            request.patch_version or "7.36",
        )

        if not raw.get("success"):
            d = raw.get("diagnostics") or {}
            return RecognitionResponse(
                success=False,
                error=raw.get("error", "recognition failed"),
                diagnostics=RecognitionDiagnostics(
                    anchor_confidence=d.get("anchor_confidence"),
                    roi_count=d.get("roi_count"),
                    warnings=list(d.get("warnings") or []),
                    processing_time_ms=d.get("processing_time_ms"),
                ),
            )

        extras = raw["draft_extras"]
        draft_state = DraftState(**extras)

        d = raw.get("diagnostics") or {}
        diagnostics = RecognitionDiagnostics(
            anchor_confidence=d.get("anchor_confidence"),
            roi_count=d.get("roi_count"),
            warnings=list(d.get("warnings") or []),
            processing_time_ms=d.get("processing_time_ms"),
        )

        recognition_id = f"rec_{int(hashlib.sha256(image_bytes).hexdigest()[:8], 16) % (10**8):08d}"

        return RecognitionResponse(
            success=True,
            draft_state=draft_state,
            diagnostics=diagnostics,
            recognition_id=recognition_id,
        )

    except Exception as e:
        import traceback

        traceback.print_exc()
        return RecognitionResponse(success=False, error=f"Server error: {str(e)}")
