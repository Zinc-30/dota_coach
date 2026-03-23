"""
Tests for S04 Icon Matcher and Dependencies.
Injects mock cv2 to avoid OpenCV dependency errors.
"""

import sys
import unittest
from unittest.mock import MagicMock, patch

# 1. 前置拦截 cv2 导入
if 'cv2' not in sys.modules:
    mock_cv2 = MagicMock()
    mock_cv2.TM_CCOEFF_NORMED = 5 
    mock_cv2.COLOR_BGR2GRAY = 6
    mock_cv2.IMREAD_COLOR = 1
    
    # Mock return values for methods
    mock_img = MagicMock()
    mock_img.shape = (90, 160)
    mock_cv2.imread.return_value = mock_img
    mock_cv2.cvtColor.return_value = mock_img
    mock_cv2.resize.return_value = mock_img
    
    sys.modules['cv2'] = mock_cv2
    sys.modules['numpy'] = MagicMock()

# Now import S04 code
from src.data_pipeline.icon_matcher import IconMatcher
from src.data_pipeline.match_types import ConfidenceLevel

class TestIconMatcher(unittest.TestCase):
    
    def setUp(self):
        # Mock entities list
        self.mock_entities = [
            {"entity_id": "ability_anti_mage_mana_break", "entity_type": "ability"},
            {"entity_id": "ability_puck_illusory_orb", "entity_type": "ability"},
        ]

    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_orb_features')
    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_template_ncc')
    def test_high_confidence_match(self, mock_ncc, mock_orb):
        """模拟高置信度返回，检查 needs_review 是否为 False"""
        mock_orb.return_value = ["ability_anti_mage_mana_break"]
        mock_ncc.return_value = {"ability_anti_mage_mana_break": 0.92}
        
        matcher = IconMatcher(self.mock_entities, icon_dir="mock_dir", threshold=0.7)
        res = matcher.match_roi("slot_1", "dummy_roi.png")
        
        self.assertEqual(res.confidence_level, ConfidenceLevel.HIGH)
        self.assertFalse(res.needs_review)
        self.assertEqual(res.entity_id, "ability_anti_mage_mana_break")
        self.assertEqual(res.confidence, 0.92)

    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_orb_features')
    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_template_ncc')
    def test_low_confidence_needs_review(self, mock_ncc, mock_orb):
        """模拟低于阈值的匹配 (threshold=0.7)，验证强制复核逻辑"""
        mock_orb.return_value = ["ability_puck_illusory_orb"]
        mock_ncc.return_value = {"ability_puck_illusory_orb": 0.65}
        
        matcher = IconMatcher(self.mock_entities, icon_dir="mock_dir", threshold=0.7)
        res = matcher.match_roi("slot_2", "dummy_roi.png")
        
        self.assertEqual(res.confidence_level, ConfidenceLevel.LOW)
        self.assertTrue(res.needs_review)
        self.assertEqual(res.entity_id, "ability_puck_illusory_orb")
        self.assertEqual(res.confidence, 0.65)

    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_orb_features')
    def test_unknown_match(self, mock_orb):
        """模拟特征提取失败返回空集，触发 UNKNOWN 状态"""
        mock_orb.return_value = []
        
        matcher = IconMatcher(self.mock_entities, icon_dir="mock_dir", threshold=0.7)
        res = matcher.match_roi("slot_3", "black_img.png")
        
        self.assertEqual(res.confidence_level, ConfidenceLevel.UNKNOWN)
        self.assertIsNone(res.entity_id)
        self.assertTrue(res.needs_review)

    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_orb_features')
    @patch('src.data_pipeline.icon_matcher.IconMatcher._match_template_ncc')
    def test_gap_too_small_needs_review(self, mock_ncc, mock_orb):
        """Top 1 and Top 2 gap is less than 0.05, triggers needs_review despite high confidence"""
        mock_orb.return_value = ["ability_A", "ability_B"]
        # gap = 0.95 - 0.92 = 0.03 < 0.05
        mock_ncc.return_value = {"ability_A": 0.95, "ability_B": 0.92}
        
        matcher = IconMatcher(self.mock_entities, icon_dir="mock_dir", threshold=0.7)
        res = matcher.match_roi("slot_4", "dummy_roi.png")
        
        self.assertEqual(res.confidence_level, ConfidenceLevel.HIGH) # Level is still HIGH
        self.assertTrue(res.needs_review)                            # But it needs review!
        self.assertEqual(res.entity_id, "ability_A")

if __name__ == "__main__":
    unittest.main()
