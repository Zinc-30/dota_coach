"""
S05 Recognition API - POST /api/v1/recognition/screenshot
"""
import sys
import os
import base64
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import json

# Add src to path for data pipeline access
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(project_root, 'src'))

try:
    from data_pipeline.roi_locator import ROILocator, ROIExtractionResult
except ImportError:
    print("[WARNING] Could not import ROILocator - using mock mode")
    ROILocator = None


# ============================================================================
# Pydantic Models
# ============================================================================

class RecognitionRequest(BaseModel):
    image_base64: str
    match_mode: Optional[str] = "ability_draft"
    patch_version: Optional[str] = "7.36"


class SlotRecognition(BaseModel):
    slot_key: str
    entity_id: Optional[str] = None
    confidence: float = 0.0
    needs_review: bool = False


class DraftState(BaseModel):
    match_mode: str
    patch_version: str
    player_slot: int  # 1-10
    available_abilities: list  # entity_id list
    picked_by_player: dict  # slot_key -> entity_id
    hero_by_player: dict  # slot_key -> entity_id
    current_turn_player: int  # 1-10
    confidence_by_slot: dict  # slot_key -> float (0-1)
    needs_review_slots: list  # slot_key list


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
# Service Layer
# ============================================================================

def _extract_image_dimensions_from_base64(image_base64: str) -> Optional[tuple]:
    """
    Extract image dimensions from base64 data
    Returns: (width, height) or None if extraction fails
    """
    try:
        # Simple heuristic: for most JPEG/PNG, dimensions are encoded
        # For now, return common screenshot dimensions
        # In production, parse actual image headers
        return (1920, 1080)  # Default assumption
    except Exception:
        return None


def _mock_s03_s04_results(image_base64: str) -> dict:
    """
    Mock S03 & S04 recognition results
    In production, this would call real S03 ROILocator and S04 IconMatcher
    """
    # Simulate mock recognition results for testing
    return {
        "slots": {
            "player_1_hero": {
                "entity_id": "hero_1",  # Anti-Mage
                "confidence": 0.92,
                "needs_review": False
            },
            "player_1_ability_1": {
                "entity_id": "ability_antimage_mana_break",
                "confidence": 0.88,
                "needs_review": False
            },
            "player_1_ability_2": {
                "entity_id": "ability_antimage_blink",
                "confidence": 0.75,
                "needs_review": True
            },
            "player_1_ability_3": {
                "entity_id": None,  # Unknown
                "confidence": 0.42,
                "needs_review": True
            },
            "player_1_ability_4": {
                "entity_id": None,
                "confidence": 0.0,
                "needs_review": False
            },
            "player_2_hero": {
                "entity_id": "hero_2",  # Axe
                "confidence": 0.89,
                "needs_review": False
            },
            "player_2_ability_1": {
                "entity_id": "ability_axe_battle_hunger",
                "confidence": 0.91,
                "needs_review": False
            },
            "player_3_hero": {
                "entity_id": "hero_15",  # Mirana
                "confidence": 0.86,
                "needs_review": False
            },
            "player_3_ability_1": {
                "entity_id": "ability_mirana_arrow",
                "confidence": 0.85,
                "needs_review": False
            },
        },
        "available_abilities": [
            "ability_antimage_mana_break",
            "ability_antimage_blink",
            "ability_axe_battle_hunger",
            "ability_mirana_arrow",
            "ability_pudge_hook",
            "ability_storm_spirit_ball_lightning",
            "ability_sven_storm_bolt",
            "ability_axe_berserkers_call",
        ],
        "diagnostics": {
            "anchor_confidence": 0.95,
            "roi_count": 14,
            "warnings": [],
            "processing_time_ms": 145
        }
    }


def _assemble_draft_state(recognition_results: dict, request: RecognitionRequest) -> DraftState:
    """Assemble DraftState from S03/S04 recognition results"""
    
    slots = recognition_results.get("slots", {})
    available_abilities = recognition_results.get("available_abilities", [])
    
    # Build picked_by_player and hero_by_player from slots
    picked_by_player = {}
    hero_by_player = {}
    confidence_by_slot = {}
    needs_review_slots = []
    
    for slot_key, slot_data in slots.items():
        entity_id = slot_data.get("entity_id")
        confidence = slot_data.get("confidence", 0.0)
        needs_review = slot_data.get("needs_review", False)
        
        confidence_by_slot[slot_key] = confidence
        
        if needs_review:
            needs_review_slots.append(slot_key)
        
        if slot_key.endswith("_hero"):
            if entity_id:
                hero_by_player[slot_key] = entity_id
            else:
                hero_by_player[slot_key] = None
        elif "_ability_" in slot_key:
            if entity_id:
                picked_by_player[slot_key] = entity_id
            else:
                picked_by_player[slot_key] = None
    
    # Determine current_turn_player (mock: always player 3)
    current_turn_player = 3
    
    draft_state = DraftState(
        match_mode=request.match_mode or "ability_draft",
        patch_version=request.patch_version or "7.36",
        player_slot=3,  # Local player is always slot 3 in mock
        available_abilities=available_abilities,
        picked_by_player=picked_by_player,
        hero_by_player=hero_by_player,
        current_turn_player=current_turn_player,
        confidence_by_slot=confidence_by_slot,
        needs_review_slots=needs_review_slots
    )
    
    return draft_state


# ============================================================================
# API Endpoints
# ============================================================================

@router.post("/recognition/screenshot", response_model=RecognitionResponse)
async def recognize_screenshot(request: RecognitionRequest) -> RecognitionResponse:
    """
    S05: Recognize screenshot and assemble DraftState
    
    Input:
    - image_base64: Base64 encoded screenshot
    - match_mode: (optional) "ability_draft" or other modes
    - patch_version: (optional) Dota 2 patch version
    
    Output:
    - success: bool
    - draft_state: DraftState or null
    - diagnostics: Debug info
    - error: Error message if failed
    """
    try:
        # Validate input
        if not request.image_base64:
            return RecognitionResponse(
                success=False,
                error="image_base64 is required"
            )
        
        # Decode base64 to verify it's valid
        try:
            image_bytes = base64.b64decode(request.image_base64)
        except Exception as e:
            return RecognitionResponse(
                success=False,
                error=f"Invalid base64 encoding: {str(e)}"
            )
        
        # Call S03 & S04 processing (mock for now)
        recognition_results = _mock_s03_s04_results(request.image_base64)
        
        # Assemble DraftState
        draft_state = _assemble_draft_state(recognition_results, request)
        
        # Build diagnostics
        diagnostics = RecognitionDiagnostics(
            **recognition_results.get("diagnostics", {})
        )
        
        # Generate recognition_id
        recognition_id = f"rec_{hash(request.image_base64[:100]) % (10**8):08d}"
        
        return RecognitionResponse(
            success=True,
            draft_state=draft_state,
            diagnostics=diagnostics,
            recognition_id=recognition_id
        )
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return RecognitionResponse(
            success=False,
            error=f"Server error: {str(e)}"
        )
