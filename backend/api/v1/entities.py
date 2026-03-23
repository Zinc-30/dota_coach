"""
S02/S05 Support - Entity Search API
"""
from fastapi import APIRouter, Query
from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel
import json
import os
from pathlib import Path


class SearchResult(BaseModel):
    entity_id: str
    entity_type: str  # "hero" or "ability"
    canonical_name_en: str
    canonical_name_zh: str
    matched_by: str  # "exact", "prefix", "fuzzy"
    score: float  # 0.0 - 1.0


class SearchResponse(BaseModel):
    results: List[SearchResult]
    total: int


router = APIRouter()

# -----------------------------------------------------------------------------
# Entity Data Loading
# -----------------------------------------------------------------------------
_ENTITIES_CACHE: Dict[str, Any] = {}

def get_entities() -> Dict[str, Any]:
    """Lazy load entities from standardized_entities.json"""
    global _ENTITIES_CACHE
    if not _ENTITIES_CACHE:
        data_path = Path(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))) / '..' / 'data' / 'processed' / 'standardized_entities.json'
        # Adjust for test environments
        if not data_path.exists():
             data_path = Path(__file__).parent.parent.parent.parent / 'data' / 'processed' / 'standardized_entities.json'
             
        try:
            with open(data_path, 'r', encoding='utf-8') as f:
                raw_entities = json.load(f)
                for e in raw_entities:
                    _ENTITIES_CACHE[e['entity_id']] = e
            print(f"[S02] Loaded {len(_ENTITIES_CACHE)} entities from {data_path}")
        except Exception as e:
            print(f"[S02] Failed to load entities: {e}")
    return _ENTITIES_CACHE


# -----------------------------------------------------------------------------
# Search Logic
# -----------------------------------------------------------------------------
def calculate_match_score(query: str, entity: Dict[str, Any]) -> Tuple[float, str]:
    """
    Calculate match score based on precision hierarchy:
    Exact > Prefix > Fuzzy
    
    Priority rules:
    1. Exact match on canonical names (en/zh) or entity_id: score 1.0, "exact"
    2. Exact match on aliases: score 0.95, "exact"
    3. Prefix match on canonical names / search_tokens: score 0.8 - 0.9, "prefix"
       (Shorter query on longer text gets slightly lower score)
    4. Fuzzy/Substring match on names/aliases: score 0.4 - 0.7, "fuzzy"
    """
    q = query.lower().strip()
    if not q:
        return 0.0, ""
        
    score = 0.0
    matched_by = ""
    
    # 1. Check Exact Matches
    en_lower = entity.get('canonical_name_en', '').lower()
    zh_lower = entity.get('canonical_name_zh', '').lower()
    entity_id = entity.get('entity_id', '').lower()
    
    if q == en_lower or q == zh_lower or q == entity_id:
        return 1.0, "exact"
        
    aliases = [a.lower() for a in entity.get('aliases', [])]
    if q in aliases:
        return 0.95, "exact"
        
    # 2. Check Prefix Matches
    if en_lower.startswith(q) or zh_lower.startswith(q):
        # Base prefix score 0.85, bonus for covering more of the word
        len_ratio = len(q) / max(len(en_lower), 1)
        score = 0.85 + (0.05 * len_ratio)
        matched_by = "prefix"
        
    # Check search_tokens prefix
    search_tokens = [t.lower() for t in entity.get('search_tokens', [])]
    if not matched_by:
        for token in search_tokens:
            if token.startswith(q):
                score = max(score, 0.80 + (0.05 * (len(q) / max(len(token), 1))))
                matched_by = "prefix"
                
    # Check alias prefix
    if not matched_by:
        for alias in aliases:
            if alias.startswith(q):
                score = max(score, 0.75 + (0.05 * (len(q) / max(len(alias), 1))))
                matched_by = "prefix"
                
    # 3. Check Fuzzy/Substring Matches
    if not matched_by:
        if q in en_lower or q in zh_lower or q in entity_id:
            score = 0.6 + (0.1 * (len(q) / max(len(en_lower), 1)))
            matched_by = "fuzzy"
        else:
            for alias in aliases:
                if q in alias:
                    score = max(score, 0.5 + (0.1 * (len(q) / max(len(alias), 1))))
                    matched_by = "fuzzy"
                    
    return score, matched_by

# -----------------------------------------------------------------------------
# API Endpoints
# -----------------------------------------------------------------------------
@router.get("/entities/search", response_model=SearchResponse)
async def search_entities(
    q: str = Query(..., description="Search query"),
    type: Optional[str] = Query(None, description="Filter by type: 'hero' or 'ability' or 'all'"),
    limit: int = Query(10, ge=1, le=100, description="Result limit")
) -> SearchResponse:
    """
    S02: Search entities by name, alias, or entity_id
    
    Query parameters:
    - q: Search query (required)
    - type: Filter by "hero", "ability" or "all" (optional, default: all)
    - limit: Max results (default 10, max 100)
    """
    
    entities = get_entities()
    results = []
    
    for entity_id, entity in entities.items():
        # Filter by type if specified
        if type and type != 'all' and entity.get("entity_type") != type:
            continue
        
        # Calculate matching score
        score, matched_by = calculate_match_score(q, entity)
        
        if score > 0:
            results.append(SearchResult(
                entity_id=entity["entity_id"],
                entity_type=entity.get("entity_type", "unknown"),
                canonical_name_en=entity.get("canonical_name_en", ""),
                canonical_name_zh=entity.get("canonical_name_zh", ""),
                matched_by=matched_by,
                score=score
            ))
    
    # Sort by score (descending) and limit
    results.sort(key=lambda r: r.score, reverse=True)
    results = results[:limit]
    
    return SearchResponse(
        results=results,
        total=len(results)  # Returning total matching before limit helps frontend know if there are more
    )
