"""
S04 Match Types
Enum and Dataclass definitions for Icon Matching pipeline.
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict

class ConfidenceLevel(Enum):
    """
    Confidence levels for icon matching results.
    HIGH: >= 0.85
    MEDIUM: 0.7 <= Score < 0.85
    LOW: < 0.7 (Triggers needs_review = True)
    UNKNOWN: < 0.3 or unable to extract features
    """
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"

@dataclass
class IconMatchResult:
    """Represents a matching result for a single slot."""
    slot_id: str
    entity_id: Optional[str]        # None if UNKNOWN
    confidence: float               # 0.0 ~ 1.0
    confidence_level: ConfidenceLevel
    needs_review: bool              # True if confidence < 0.7 or gap is too small
    raw_score_detail: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            "slot_key": self.slot_id,
            "entity_id": self.entity_id,
            "confidence": round(self.confidence, 4),
            "confidence_level": self.confidence_level.value,
            "needs_review": self.needs_review,
            "raw_score_detail": {k: round(v, 4) for k, v in self.raw_score_detail.items()}
        }
