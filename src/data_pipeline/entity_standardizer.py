"""
Entity Standardization Logic

Core pipeline to convert OpenDota raw data into standardized entity models.
Handles hero/ability normalization and Chinese name/alias mapping.
"""

import re
from typing import Dict, List, Any, Tuple
from datetime import datetime
from .schema import StandardizedEntity, EntityType, ValidationResult


# OpenDota 英雄名称映射表（从 npc_dota_hero_* 到人类可读名称）
OPENDOTA_HERO_NAME_MAP = {
    'npc_dota_hero_antimage': 'Anti-Mage',
    'npc_dota_hero_axe': 'Axe',
    'npc_dota_hero_bane': 'Bane',
    'npc_dota_hero_bloodseeker': 'Bloodseeker',
    'npc_dota_hero_crystal_maiden': 'Crystal Maiden',
    'npc_dota_hero_drow_ranger': 'Drow Ranger',
    'npc_dota_hero_earthshaker': 'Earthshaker',
    'npc_dota_hero_juggernaut': 'Juggernaut',
    'npc_dota_hero_mirana': 'Mirana',
    'npc_dota_hero_morphling': 'Morphling',
    'npc_dota_hero_nevermore': 'Shadow Fiend',
    'npc_dota_hero_phantom_lancer': 'Phantom Lancer',
    'npc_dota_hero_puck': 'Puck',
    'npc_dota_hero_pudge': 'Pudge',
    'npc_dota_hero_razor': 'Razor',
    'npc_dota_hero_sand_king': 'Sand King',
    'npc_dota_hero_storm_spirit': 'Storm Spirit',
    'npc_dota_hero_sven': 'Sven',
    'npc_dota_hero_tiny': 'Tiny',
    'npc_dota_hero_vengefulspirit': 'Vengeful Spirit',
    'npc_dota_hero_windrunner': 'Windranger',
    'npc_dota_hero_zuus': 'Zeus',
}

# 中文别名与拼音映射表
CHINESE_HERO_ALIASES = {
    'anti_mage': {
        'zh': '反法师',
        'aliases': ['AM', '反法', '反法师', 'anti-mage', 'Anti-Mage'],
        'search_tokens': ['anti', 'mage', 'am', 'fan', 'fa', 'shi']
    },
    'axe': {
        'zh': '斧王',
        'aliases': ['FW', '斧王', 'axe', 'Axe'],
        'search_tokens': ['axe', 'fu', 'wang']
    },
    'bane': {
        'zh': '梦魇',
        'aliases': ['Bane', '梦魇', 'bane'],
        'search_tokens': ['bane', 'mengyao', '梦']
    },
    'bloodseeker': {
        'zh': '血魔',
        'aliases': ['BS', '血魔', 'bloodseeker', '血熊', 'Bloodseeker'],
        'search_tokens': ['blood', 'seeker', 'bs', 'xue', 'mo']
    },
    'crystal_maiden': {
        'zh': '水晶室女',
        'aliases': ['CM', 'CM', '水晶', '室女', 'crystal maiden', 'Crystal Maiden'],
        'search_tokens': ['crystal', 'maiden', 'cm', 'shui', 'jing']
    },
    'drow_ranger': {
        'zh': '哨兵',
        'aliases': ['DW', '哨兵', 'drow ranger', '杜罗', 'Drow Ranger'],
        'search_tokens': ['drow', 'ranger', 'dw', 'shao', 'bing']
    },
    'earthshaker': {
        'zh': '地卜师',
        'aliases': ['ES', '地卜师', 'earthshaker', '地震', 'Earthshaker'],
        'search_tokens': ['earth', 'shaker', 'es', 'di', 'bu']
    },
    'juggernaut': {
        'zh': '骑士',
        'aliases': ['Juggernaut', '裁判', '骑士', 'juggernaut'],
        'search_tokens': ['juggernaut', 'qishi', 'caipan']
    },
    'mirana': {
        'zh': '米拉娜',
        'aliases': ['Mirana', '米拉娜', '米拉', 'mirana', '箭头妹'],
        'search_tokens': ['mirana', 'mi', 'la', 'na']
    },
    'morphling': {
        'zh': '变体精灵',
        'aliases': ['Morph', '变体精灵', '变体', 'morphling'],
        'search_tokens': ['morph', 'biante', 'jinglin', '变体']
    },
    'shadow_fiend': {
        'zh': '影魔',
        'aliases': ['SF', '影魔', 'shadow fiend', '幽鬼', 'Shadow Fiend'],
        'search_tokens': ['shadow', 'fiend', 'sf', 'yingmo', 'youguai']
    },
    'phantom_lancer': {
        'zh': '幻影长枪手',
        'aliases': ['PL', '幻影长枪', '幻影', 'phantom lancer', 'Phantom Lancer'],
        'search_tokens': ['phantom', 'lancer', 'pl', 'huanying', 'changun']
    },
    'puck': {
        'zh': '帕克',
        'aliases': ['Puck', '帕克', 'puck', '精灵龙'],
        'search_tokens': ['puck', 'pak', 'ke']
    },
    'pudge': {
        'zh': '屠夫',
        'aliases': ['Pudge', '屠夫', 'pudge', '胖子', '大胖'],
        'search_tokens': ['pudge', 'tu', 'fu', 'pangzi']
    },
    'razor': {
        'zh': '雷兹',
        'aliases': ['Razor', '雷兹', 'razor', '电狐狸'],
        'search_tokens': ['razor', 'leiz', '雷']
    },
    'sand_king': {
        'zh': '沙王',
        'aliases': ['SK', '沙王', 'sand king', 'Sand King'],
        'search_tokens': ['sand', 'king', 'sk', 'sha', 'wang']
    },
    'storm_spirit': {
        'zh': '风暴之灵',
        'aliases': ['SS', '风暴之灵', '风暴', 'storm spirit', 'Storm Spirit'],
        'search_tokens': ['storm', 'spirit', 'ss', 'fengbao', 'zhiling']
    },
    'sven': {
        'zh': '剑圣',
        'aliases': ['Sven', '剑圣', 'sven', 'Sven'],
        'search_tokens': ['sven', 'sven', 'jian', 'sheng']
    },
    'tiny': {
        'zh': '小小',
        'aliases': ['Tiny', '小小', 'tiny'],
        'search_tokens': ['tiny', 'xiao', 'xiaoxiao']
    },
    'vengeful_spirit': {
        'zh': '复仇之魂',
        'aliases': ['VS', '复仇之魂', 'vengeful spirit', 'Vengeful Spirit'],
        'search_tokens': ['vengeful', 'spirit', 'vs', 'fuchou', 'zhihun']
    },
    'windranger': {
        'zh': '风行者',
        'aliases': ['WR', '风行者', 'windranger', 'Windranger'],
        'search_tokens': ['wind', 'ranger', 'wr', 'fengxing', 'zhe']
    },
    'zeus': {
        'zh': '宙斯',
        'aliases': ['Zeus', '宙斯', 'zeus', 'Zuus'],
        'search_tokens': ['zeus', 'zhouci', '宙']
    },
}

# 技能中文别名示例
CHINESE_ABILITY_ALIASES = {
    'anti_mage_mana_break': {
        'zh': '法力破裂',
        'aliases': ['法力破裂', 'mana_break', 'Mana Break'],
    },
    'anti_mage_blink': {
        'zh': '闪烁',
        'aliases': ['闪烁', 'blink', 'Blink'],
    },
    'axe_battle_hunger': {
        'zh': '战斗饥饿',
        'aliases': ['战斗饥饿', '饥饿', 'Battle Hunger'],
    },
}


class EntityStandardizer:
    """Convert OpenDota raw data to standardized entities"""
    
    def __init__(self, patch_version: str = "7.36"):
        """
        Initialize standardizer
        
        Args:
            patch_version: Current Dota 2 patch version
        """
        self.patch_version = patch_version
        self.validation_result = ValidationResult()
    
    def standardize_heroes(self, opendota_heroes: Dict[int, Dict[str, Any]]) -> List[StandardizedEntity]:
        """
        Convert OpenDota heroes to standardized entities
        
        Args:
            opendota_heroes: Dict from OpenDota API (keyed by hero_id)
            
        Returns:
            List of StandardizedEntity with entity_type=HERO
        """
        entities = []
        
        for hero_id, hero_data in opendota_heroes.items():
            # Get OpenDota internal name
            opendota_name = hero_data.get('name', '')

            # canonical_name_en priority:
            # 1) OpenDota readable localized_name
            # 2) local mapping table
            # 3) sanitized fallback from npc_dota_hero_* key
            readable_name = hero_data.get('localized_name')
            canonical_name_en = (readable_name.strip() if isinstance(readable_name, str) else '')
            if not canonical_name_en:
                canonical_name_en = OPENDOTA_HERO_NAME_MAP.get(opendota_name, '')
            if not canonical_name_en:
                canonical_name_en = self._fallback_hero_name(opendota_name)
            
            # Generate entity_id from human name
            entity_id = self._to_snake_case(canonical_name_en)
            entity_id = f"hero_{entity_id}"
            
            # Get Chinese name from mapping
            hero_key = self._to_snake_case(canonical_name_en)
            chinese_mapping = CHINESE_HERO_ALIASES.get(hero_key, {})
            canonical_name_zh = chinese_mapping.get('zh', f'{canonical_name_en}(待补充)')
            
            # Collect aliases
            aliases = self._collect_hero_aliases(canonical_name_en, hero_key, chinese_mapping)
            
            # Generate search tokens
            search_tokens = self._generate_search_tokens(canonical_name_en, canonical_name_zh)
            
            entity = StandardizedEntity(
                entity_id=entity_id,
                entity_type=EntityType.HERO,
                canonical_name_en=canonical_name_en,
                canonical_name_zh=canonical_name_zh,
                aliases=aliases,
                search_tokens=search_tokens,
                patch_version=self.patch_version,
                description_en=hero_data.get('localized_name', canonical_name_en),
                opendota_id=int(hero_id)
            )
            
            entities.append(entity)
        
        self.validation_result.heroes_count = len(entities)
        return entities
    
    def standardize_abilities(self, opendota_abilities: Dict[str, Dict[str, Any]], 
                             hero_entities: List[StandardizedEntity]) -> List[StandardizedEntity]:
        """
        Convert OpenDota abilities to standardized entities
        
        Args:
            opendota_abilities: Dict from OpenDota API (keyed by ability_name_key)
            hero_entities: List of standardized hero entities for cross-reference
            
        Returns:
            List of StandardizedEntity with entity_type=ABILITY
        """
        entities = []
        
        for ability_key, ability_data in opendota_abilities.items():
            # Skip base abilities and empty abilities
            if ability_key in ['dota_base_ability', 'dota_empty_ability', 'special_bonus_attributes']:
                continue
            
            # Try to get name from data, or use key as fallback
            name_en = ability_data.get('dname', '') or ability_data.get('name', '') or ability_key
            
            # Skip if no meaningful name
            if not name_en or name_en.startswith('DOTA'):
                continue
            
            # Generate entity_id from stable OpenDota ability key (not dname)
            ability_entity_key = self._normalize_ability_key(ability_key)
            entity_id = f"ability_{ability_entity_key}"

            # Get Chinese name from mapping
            ability_mapping = CHINESE_ABILITY_ALIASES.get(ability_entity_key, {})
            canonical_name_zh = ability_mapping.get('zh', f'{name_en}(待补充)')
            
            # Collect aliases
            aliases = self._collect_ability_aliases(name_en, ability_mapping)
            
            # Generate search tokens
            search_tokens = self._generate_search_tokens(name_en, canonical_name_zh)
            
            entity = StandardizedEntity(
                entity_id=entity_id,
                entity_type=EntityType.ABILITY,
                canonical_name_en=name_en,
                canonical_name_zh=canonical_name_zh,
                aliases=aliases,
                search_tokens=search_tokens,
                patch_version=self.patch_version,
                opendota_id=self._extract_stable_opendota_id(ability_data)
            )
            
            entities.append(entity)
        
        self.validation_result.abilities_count = len(entities)
        return entities
    
    def standardize_all(self, opendota_heroes: Dict, opendota_abilities: Dict) -> List[StandardizedEntity]:
        """Standardize both heroes and abilities in one call"""
        heroes = self.standardize_heroes(opendota_heroes)
        abilities = self.standardize_abilities(opendota_abilities, heroes)
        return heroes + abilities
    
    def _fallback_hero_name(self, opendota_name: str) -> str:
        """Fallback readable hero name from npc_dota_hero_* key"""
        if not opendota_name:
            return ''
        base = opendota_name.replace('npc_dota_hero_', '')
        words = [w.capitalize() for w in base.split('_') if w]
        return ' '.join(words) if words else opendota_name

    def _normalize_ability_key(self, ability_key: str) -> str:
        """Normalize OpenDota ability key into a stable entity-id suffix"""
        key = (ability_key or '').strip().lower()
        key = re.sub(r'[^a-z0-9_]+', '_', key)
        key = re.sub(r'_+', '_', key).strip('_')
        return key or 'unknown_ability'

    def _extract_stable_opendota_id(self, ability_data: Dict[str, Any]):
        """Return stable OpenDota ability id when available, otherwise None"""
        raw_id = ability_data.get('id')
        if isinstance(raw_id, int):
            return raw_id
        if isinstance(raw_id, str) and raw_id.isdigit():
            return int(raw_id)
        return None

    def _to_snake_case(self, text: str) -> str:
        """Convert PascalCase/kebab-case to snake_case"""
        # Handle PascalCase
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', text)
        # Handle transitions like "PDxxx" -> "p_dxxx"
        result = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()
        # Handle hyphens (convert to underscore)
        result = result.replace('-', '_')
        # Remove special characters except underscore
        result = re.sub(r'[^\w]', '', result)
        # Collapse multiple underscores into single
        result = re.sub(r'_+', '_', result)
        return result
    
    def _collect_hero_aliases(self, name_en: str, hero_key: str, mapping: Dict) -> List[str]:
        """Collect all aliases for a hero"""
        aliases = set()
        
        # English name variants
        aliases.add(name_en)
        aliases.add(self._to_snake_case(name_en))
        
        # From mapping
        if 'aliases' in mapping:
            aliases.update(mapping['aliases'])
        
        # Chinese name
        if 'zh' in mapping:
            aliases.add(mapping['zh'])
        
        return sorted(list(aliases))
    
    def _collect_ability_aliases(self, name_en: str, mapping: Dict) -> List[str]:
        """Collect all aliases for an ability"""
        aliases = set()
        
        # English variants
        aliases.add(name_en)
        aliases.add(self._to_snake_case(name_en))
        
        # From mapping
        if 'aliases' in mapping:
            aliases.update(mapping['aliases'])
        
        # Chinese
        if 'zh' in mapping:
            aliases.add(mapping['zh'])
        
        return sorted(list(aliases))
    
    def _generate_search_tokens(self, name_en: str, name_zh: str = '') -> List[str]:
        """Generate search tokens from English and Chinese names"""
        tokens = set()
        
        # English tokens
        tokens.update(re.findall(r'\b\w+\b', name_en.lower()))
        
        # Snake case tokens
        for part in self._to_snake_case(name_en).split('_'):
            if part:
                tokens.add(part)
        
        # Chinese character tokens (simplified pinyin simulation)
        for char in name_zh:
            if ord(char) >= 0x4E00:  # Chinese character
                tokens.add(char)
        
        return sorted(list(tokens))
