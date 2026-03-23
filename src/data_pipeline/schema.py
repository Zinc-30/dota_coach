"""
Entity Schema Definition for Standardized Hero/Ability Data

This module defines the canonical schema for hero and ability entities,
ensuring consistent representation across the entire pipeline.

Contract: JSON Schema for entity_id, entity_type, canonical_name_en, etc.
"""

from dataclasses import dataclass, asdict
from typing import List, Optional
from enum import Enum


class EntityType(Enum):
    """标准化实体类型枚举"""
    HERO = "hero"
    ABILITY = "ability"


@dataclass
class StandardizedEntity:
    """
    标准化实体模型 - S01 输出契约
    
    Fields:
    - entity_id: 全局唯一标识 (format: "hero_<snake_case>" or "ability_<hero_snake_case>_<ability_name>")
    - entity_type: hero | ability
    - canonical_name_en: 官方英文名（OpenDota 标准）
    - canonical_name_zh: 标准中文名
    - aliases: 所有已知别名列表 (en + zh)
    - search_tokens: 搜索分词（支持拼音、缩写、变体）
    - patch_version: 最后更新版本号
    """
    
    entity_id: str                  # "hero_anti_mage" / "ability_anti_mage_mana_break"
    entity_type: EntityType         # EntityType.HERO or EntityType.ABILITY
    canonical_name_en: str          # "Anti-Mage" / "Mana Break"
    canonical_name_zh: str          # "反法师" / "法力破裂"
    aliases: List[str]              # ["AM", "反法", "法力破裂", "mana_break", ...]
    search_tokens: List[str]        # ["anti", "mage", "am", "fan", "fa", ...]
    patch_version: str              # "7.36"
    
    # Optional extended fields
    description_en: Optional[str] = None
    description_zh: Optional[str] = None
    opendota_id: Optional[int] = None  # OpenDota 原始 ID
    
    def to_dict(self):
        """Convert to dictionary, handling Enum serialization"""
        data = asdict(self)
        data['entity_type'] = self.entity_type.value
        return data
    
    def to_json_compatible(self):
        """Return JSON-serializable dict"""
        return self.to_dict()


class ValidationResult:
    """数据校验结果"""
    def __init__(self):
        self.total_entities = 0
        self.heroes_count = 0
        self.abilities_count = 0
        self.duplicate_ids = []
        self.missing_fields = []
        self.missing_chinese_names = []
        self.duplicate_aliases = []
        self.errors = []
    
    def to_dict(self):
        return {
            'total_entities': self.total_entities,
            'heroes_count': self.heroes_count,
            'abilities_count': self.abilities_count,
            'duplicate_ids': self.duplicate_ids,
            'missing_fields': self.missing_fields,
            'missing_chinese_names': self.missing_chinese_names,
            'duplicate_aliases': self.duplicate_aliases,
            'total_errors': len(self.errors),
            'errors': self.errors[:10]  # Limit to first 10 for readability
        }
