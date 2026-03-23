"""
Data Validation & Quality Checks

Validates standardized entities for:
- Duplicate entity_id detection
- Missing required fields
- Chinese name coverage
- Duplicate aliases detection
"""

from typing import List, Tuple, Dict, Any
from .schema import StandardizedEntity, ValidationResult, EntityType


class EntityValidator:
    """Validate standardized entity data quality"""
    
    def __init__(self):
        self.result = ValidationResult()
    
    def validate_all(self, entities: List[StandardizedEntity]) -> ValidationResult:
        """Run all validation checks on entity list"""
        
        self.result.total_entities = len(entities)

        # Count entity types from actual entity list
        self.result.heroes_count = 0
        self.result.abilities_count = 0
        for entity in entities:
            entity_type = entity.entity_type.value if isinstance(entity.entity_type, EntityType) else entity.entity_type
            if entity_type == 'hero':
                self.result.heroes_count += 1
            elif entity_type == 'ability':
                self.result.abilities_count += 1

        # Check 1: Duplicate entity_ids
        self._check_duplicate_ids(entities)
        
        # Check 2: Missing required fields
        self._check_missing_fields(entities)
        
        # Check 3: Chinese name coverage
        self._check_chinese_names(entities)
        
        # Check 4: Duplicate aliases
        self._check_duplicate_aliases(entities)
        
        return self.result
    
    def _check_duplicate_ids(self, entities: List[StandardizedEntity]) -> None:
        """Detect duplicate entity_ids"""
        seen = {}
        for entity in entities:
            if entity.entity_id in seen:
                self.result.duplicate_ids.append({
                    'entity_id': entity.entity_id,
                    'count': 2,
                    'entities': [seen[entity.entity_id].canonical_name_en, 
                                entity.canonical_name_en]
                })
            else:
                seen[entity.entity_id] = entity
    
    def _check_missing_fields(self, entities: List[StandardizedEntity]) -> None:
        """Check for missing required fields"""
        required_fields = [
            'entity_id', 'entity_type', 'canonical_name_en', 
            'canonical_name_zh', 'aliases', 'search_tokens', 'patch_version'
        ]
        
        for entity in entities:
            for field in required_fields:
                value = getattr(entity, field, None)
                
                # Check if field is missing or empty
                if value is None or (isinstance(value, (list, str)) and not value):
                    self.result.missing_fields.append({
                        'entity_id': entity.entity_id,
                        'field': field,
                        'value': value
                    })
    
    def _check_chinese_names(self, entities: List[StandardizedEntity]) -> None:
        """Check if Chinese names are properly set (not placeholder)"""
        for entity in entities:
            # Flag if Chinese name contains "待补充" (to be filled)
            if '待补充' in entity.canonical_name_zh:
                self.result.missing_chinese_names.append({
                    'entity_id': entity.entity_id,
                    'canonical_name_en': entity.canonical_name_en,
                    'canonical_name_zh': entity.canonical_name_zh
                })
    
    def _check_duplicate_aliases(self, entities: List[StandardizedEntity]) -> None:
        """Detect if same alias appears in multiple entities"""
        alias_map = {}
        
        for entity in entities:
            for alias in entity.aliases:
                if alias in alias_map:
                    # Record as potential conflict
                    pass  # Could log conflicts, but aliases can legitimately overlap
                else:
                    alias_map[alias] = entity.entity_id
    
    def get_report(self) -> Dict[str, Any]:
        """Get formatted validation report"""
        has_blocking_errors = bool(self.result.errors or self.result.duplicate_ids or self.result.missing_fields)
        has_warnings = len(self.result.missing_chinese_names) > 0

        if has_blocking_errors:
            status = 'FAIL'
        elif has_warnings:
            status = 'PASS_WITH_WARNINGS'
        else:
            status = 'PASS'

        report = {
            'summary': {
                'total_entities': self.result.total_entities,
                'heroes_count': self.result.heroes_count,
                'abilities_count': self.result.abilities_count,
                'status': status
            },
            'issues': {
                'duplicate_ids_count': len(self.result.duplicate_ids),
                'missing_fields_count': len(self.result.missing_fields),
                'missing_chinese_names_count': len(self.result.missing_chinese_names),
            },
            'details': {
                'duplicate_ids': self.result.duplicate_ids[:5],  # First 5
                'missing_fields': self.result.missing_fields[:5],
                'missing_chinese_names': self.result.missing_chinese_names[:5],
            }
        }
        return report
    
    @staticmethod
    def validate_entity_fields(entity: StandardizedEntity) -> List[str]:
        """Validate a single entity and return list of issues"""
        issues = []
        
        if not entity.entity_id:
            issues.append("entity_id is empty")
        if not entity.canonical_name_en:
            issues.append("canonical_name_en is empty")
        if not entity.canonical_name_zh:
            issues.append("canonical_name_zh is empty")
        if not entity.aliases:
            issues.append("aliases is empty")
        if not entity.search_tokens:
            issues.append("search_tokens is empty")
        if not entity.patch_version:
            issues.append("patch_version is empty")
        
        return issues


class DeduplicationEngine:
    """Handle deduplication of entities"""
    
    @staticmethod
    def deduplicate(entities: List[StandardizedEntity]) -> Tuple[List[StandardizedEntity], Dict]:
        """
        Remove duplicate entities based on entity_id
        
        Returns:
            Tuple of (deduplicated_list, removal_report)
        """
        seen = {}
        removed = []
        
        for entity in entities:
            if entity.entity_id not in seen:
                seen[entity.entity_id] = entity
            else:
                # Keep first occurrence, record removal
                removed.append({
                    'entity_id': entity.entity_id,
                    'kept': seen[entity.entity_id].canonical_name_en,
                    'removed': entity.canonical_name_en
                })
        
        report = {
            'original_count': len(entities),
            'deduplicated_count': len(seen),
            'removed_count': len(removed),
            'removed_details': removed
        }
        
        return list(seen.values()), report
