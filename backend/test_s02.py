import json
import unittest
from api.v1.entities import calculate_match_score

class TestEntitySearch(unittest.TestCase):
    
    def setUp(self):
        self.hero_am = {
            "entity_id": "hero_anti_mage",
            "entity_type": "hero",
            "canonical_name_en": "Anti-Mage",
            "canonical_name_zh": "反法师",
            "aliases": ["AM", "Anti-Mage", "anti-mage", "anti_mage", "反法", "反法师"],
            "search_tokens": ["anti", "mage", "反", "师", "法"]
        }
        self.ability_mana_break = {
            "entity_id": "ability_antimage_mana_break",
            "entity_type": "ability",
            "canonical_name_en": "Mana Break",
            "canonical_name_zh": "Mana Break(待补充)",
            "aliases": ["Mana Break", "mana_break"],
            "search_tokens": ["break", "mana", "充", "待", "补"]
        }

    def test_exact_match(self):
        # Full English name
        score, match_type = calculate_match_score("Anti-Mage", self.hero_am)
        self.assertEqual(score, 1.0)
        self.assertEqual(match_type, "exact")
        
        # Entity ID
        score, match_type = calculate_match_score("hero_anti_mage", self.hero_am)
        self.assertEqual(score, 1.0)
        self.assertEqual(match_type, "exact")
        
        # Chinese name
        score, match_type = calculate_match_score("反法师", self.hero_am)
        self.assertEqual(score, 1.0)
        self.assertEqual(match_type, "exact")
        
        # Alias
        score, match_type = calculate_match_score("AM", self.hero_am)
        self.assertEqual(score, 0.95)
        self.assertEqual(match_type, "exact")

    def test_prefix_match(self):
        # English Prefix
        score, match_type = calculate_match_score("Anti", self.hero_am)
        self.assertTrue(0.85 <= score < 0.95)
        self.assertEqual(match_type, "prefix")
        
        # Chinese Prefix
        score, match_type = calculate_match_score("反", self.hero_am)
        self.assertTrue(0.80 <= score < 0.95)
        self.assertEqual(match_type, "prefix")
        
        # Token Prefix
        score, match_type = calculate_match_score("mag", self.hero_am)
        self.assertTrue(0.80 <= score < 0.95)
        self.assertEqual(match_type, "prefix")

    def test_fuzzy_match(self):
        # Substring in middle
        score, match_type = calculate_match_score("-Mage", self.hero_am)
        self.assertTrue(0.4 <= score < 0.85)
        self.assertEqual(match_type, "fuzzy")
        
        # Case insensitive fuzzy
        score, match_type = calculate_match_score("mage", self.hero_am)
        self.assertEqual(match_type, "prefix")  # Matches search_token 'mage'

    def test_no_match(self):
        score, match_type = calculate_match_score("xyz", self.hero_am)
        self.assertEqual(score, 0.0)
        self.assertEqual(match_type, "")

if __name__ == '__main__':
    unittest.main()
