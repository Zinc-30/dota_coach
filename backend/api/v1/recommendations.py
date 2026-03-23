"""
推荐引擎 API v1
POST /api/v1/recommendations/next-pick
"""

from typing import Optional, List
from pydantic import BaseModel, Field
import logging
import os
from pathlib import Path
from fastapi import APIRouter, HTTPException

from .recognition import DraftState

logger = logging.getLogger(__name__)

# ============================================================================
# Pydantic 请求/响应模型
# ============================================================================

class PreferenceDimensions(BaseModel):
    """5维偏好模型"""
    aggressive: float = Field(0.0, ge=0.0, le=1.0, description="爆发(0-1)")
    defensive: float = Field(0.0, ge=0.0, le=1.0, description="控制(0-1)")
    utility: float = Field(0.0, ge=0.0, le=1.0, description="生存(0-1)")
    synergy: float = Field(0.0, ge=0.0, le=1.0, description="机动(0-1)")
    counter: float = Field(0.0, ge=0.0, le=1.0, description="发育(0-1)")


class ScoreBreakdown(BaseModel):
    """分项得分明细"""
    base_strength: float = Field(..., description="基础强度分 (0-100)")
    synergy_score: float = Field(..., description="协同分 (-50~100)")
    anti_enemy: float = Field(..., description="反制分 (-30~50)")
    preference_match: float = Field(..., description="偏好匹配分 (0-100)")


class SingleRecommendation(BaseModel):
    """单个推荐项"""
    entity_id: str = Field(..., description="技能/英雄ID")
    entity_name: str = Field(..., description="技能/英雄名称")
    total_score: float = Field(..., ge=0, le=100, description="总分")
    scores: ScoreBreakdown = Field(..., description="分项得分")
    reasoning: str = Field(..., description="推理文本")
    evidence: List[str] = Field(..., description="证据列表")
    risks: List[str] = Field(..., description="风险提示")
    fallback: Optional[List[str]] = Field(None, description="备选技能ID")


class RecommendationRequest(BaseModel):
    """推荐请求"""
    draft_state: DraftState = Field(..., description="当前草稿状态")
    preferences: Optional[PreferenceDimensions] = Field(
        default_factory=PreferenceDimensions,
        description="5维偏好(可选，默认均衡)"
    )
    top_n: int = Field(5, ge=1, le=20, description="返回前N个推荐")


class RecommendationResponse(BaseModel):
    """推荐响应"""
    success: bool
    recommendations: Optional[List[SingleRecommendation]] = None
    error: Optional[str] = None


# ============================================================================
# 推荐算法引擎
# ============================================================================

class RecommendationEngine:
    """推荐引擎类"""
    
    # 权重配置
    WEIGHTS = {
        "base_strength": 0.25,
        "synergy": 0.35,
        "anti_enemy": 0.15,
        "preference": 0.25,
    }
    
    # 技能属性映射（模拟数据）
    ABILITY_ATTRIBUTES = {
        "ability_blink": {
            "aggressive": 0.3,
            "defensive": 0.1,
            "utility": 0.2,
            "synergy": 0.9,
            "counter": 0.1,
        },
        "ability_mana_shield": {
            "aggressive": 0.2,
            "defensive": 0.5,
            "utility": 0.9,
            "synergy": 0.4,
            "counter": 0.3,
        },
        "ability_weaken": {
            "aggressive": 0.2,
            "defensive": 0.8,
            "utility": 0.4,
            "synergy": 0.3,
            "counter": 0.6,
        },
    }
    
    # 协同矩阵（模拟）
    SYNERGY_MATRIX = {
        ("ability_blink", "ability_weaken"): 15,
        ("ability_weaken", "ability_mana_shield"): 20,
    }
    
    def __init__(self, entities_data: dict):
        """
        初始化推荐引擎
        
        Args:
            entities_data: 标准化实体数据（dict, key=entity_id)
        """
        self.entities = entities_data
        logger.info(f"推荐引擎初始化，加载 {len(entities_data)} 个实体")
    
    def calculate_base_strength(self, entity_id: str) -> float:
        """计算基础强度分"""
        if entity_id not in self.entities:
            return 50.0  # 未知技能的中立分
        
        # 模拟热度评分（实际应从 OpenDota 数据获取）
        entity = self.entities[entity_id]
        
        if entity.get("entity_type") == "ability":
            # 技能基础分计算
            # 在实际系统中这应该来自 OpenDota pick rate 数据
            base = 40
            popularity = 0.7 if "blink" in entity_id else 0.4
            base += popularity * 30
            
            # 属性多样性加分
            attributes = len(self.ABILITY_ATTRIBUTES.get(entity_id, {}).keys())
            attribute_bonus = min(30, max(5, attributes * 10))
            base += attribute_bonus
            
            return min(100, base)
        else:
            # 英雄直接使用中位分
            return 60.0
    
    def calculate_synergy(self, candidate_id: str, picked_abilities: List[str]) -> float:
        """
        计算与已选技能的协同分
        
        Args:
            candidate_id: 候选技能ID
            picked_abilities: 已选技能列表
        
        Returns:
            协同分 (-50 到 100)
        """
        synergy = 50.0  # 基准中立分
        
        # 与已选技能的匹配
        for picked in picked_abilities:
            if picked == "unknown":
                synergy += 8.0  # unknown使用平均值
            else:
                # 查询协同矩阵
                pair = tuple(sorted([candidate_id, picked]))
                synergy += self.SYNERGY_MATRIX.get(pair, 5.0)
        
        # 补坑加分（模拟）
        synergy += 10.0
        
        return min(100, max(-50, synergy))
    
    def calculate_anti_enemy(self, candidate_id: str, enemy_abilities: List[str]) -> float:
        """
        计算对敌方的反制分
        
        Args:
            candidate_id: 候选技能ID
            enemy_abilities: 敌方技能列表
        
        Returns:
            反制分 (-30 到 50)
        """
        anti = 0.0
        
        for enemy in enemy_abilities:
            if enemy == "unknown":
                anti += 3.0  # unknown使用平均值
            else:
                # 模拟克制值
                if "weaken" in candidate_id and "physical" in enemy.lower():
                    anti += 20.0
                else:
                    anti += 5.0
        
        return min(50, max(-30, anti))
    
    def calculate_preference_match(
        self,
        candidate_id: str,
        preferences: PreferenceDimensions
    ) -> float:
        """
        计算与5维偏好的匹配分
        
        Args:
            candidate_id: 候选技能ID
            preferences: 用户5维偏好
        
        Returns:
            偏好匹配分 (0 到 100)
        """
        # 获取该技能的属性
        ability_attrs = self.ABILITY_ATTRIBUTES.get(
            candidate_id,
            {
                "aggressive": 0.5,
                "defensive": 0.5,
                "utility": 0.5,
                "synergy": 0.5,
                "counter": 0.5,
            }
        )
        
        # 计算加权匹配度（归一化偏好权重使之和为1，避免超过100分）
        pref_dict = preferences.model_dump()
        pref_sum = sum(pref_dict.values())
        
        if pref_sum == 0:
            # 无偏好时，使用属性平均值作为基线分
            return sum(ability_attrs.values()) / len(ability_attrs) * 100 if ability_attrs else 50.0
        
        match_score = 0.0
        for dimension, weight in pref_dict.items():
            attr_value = ability_attrs.get(dimension, 0.5)
            match_score += attr_value * (weight / pref_sum)
        
        return min(100.0, match_score * 100)
    
    def recommend(
        self,
        draft_state: DraftState,
        preferences: PreferenceDimensions,
        top_n: int = 5
    ) -> List[SingleRecommendation]:
        """
        生成推荐
        
        Args:
            draft_state: 当前草稿状态
            preferences: 用户5维偏好
            top_n: 返回前N个
        
        Returns:
            推荐列表
        """
        try:
            recommendations = []
            
            # 获取已选和敌方技能
            picked = list(draft_state.picked_by_player.values())
            picked = [p for p in picked if p]  # 过滤 None
            
            # 从候选池中评分（评分全部候选，按分数取TopN）
            for ability_id in draft_state.available_abilities:
                base_str = self.calculate_base_strength(ability_id)
                synergy = self.calculate_synergy(ability_id, picked)
                anti = self.calculate_anti_enemy(ability_id, picked)  # 模拟用picked作为敌方
                pref = self.calculate_preference_match(ability_id, preferences)
                
                # 加权求和
                total = (
                    base_str * self.WEIGHTS["base_strength"] +
                    synergy * self.WEIGHTS["synergy"] +
                    anti * self.WEIGHTS["anti_enemy"] +
                    pref * self.WEIGHTS["preference"]
                )
                
                # 获取技能名称
                entity = self.entities.get(ability_id)
                name = entity.get("canonical_name_zh", "未知") if entity else "未知"
                
                # 构建推荐项
                rec = SingleRecommendation(
                    entity_id=ability_id,
                    entity_name=name,
                    total_score=round(total, 2),
                    scores=ScoreBreakdown(
                        base_strength=round(base_str, 1),
                        synergy_score=round(synergy, 1),
                        anti_enemy=round(anti, 1),
                        preference_match=round(pref, 1),
                    ),
                    reasoning=f"推荐理由: 基础强度{base_str:.0f}, 协同{synergy:.0f}, "
                              f"克制{anti:.0f}, 偏好匹配{pref:.0f}",
                    evidence=[
                        f"Base: {base_str:.0f}/100",
                        f"Synergy: {synergy:.0f}/100",
                        f"Anti: {anti:.0f}/50",
                        f"Preference: {pref:.0f}/100",
                    ],
                    risks=["模拟风险提示"],
                    fallback=["ability_mana_shield", "ability_weaken"],
                )
                recommendations.append(rec)
            
            # 按总分降序排序
            recommendations.sort(key=lambda x: x.total_score, reverse=True)
            
            return recommendations[:top_n]
        
        except Exception as e:
            logger.error(f"推荐引擎异常: {e}")
            raise
    
    @staticmethod
    def load_entities(entities_path: str) -> dict:
        """
        从JSON加载实体数据
        
        Args:
            entities_path: 实体JSON文件路径
        
        Returns:
            实体字典
        """
        import json
        try:
            with open(entities_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return {item["entity_id"]: item for item in data}
        except Exception as e:
            logger.error(f"加载实体数据失败: {e}")
            return {}


# ============================================================================
# FastAPI 路由
# ============================================================================

router = APIRouter()

# 全局推荐引擎实例（延迟初始化）
_recommendation_engine = None


def get_recommendation_engine() -> RecommendationEngine:
    """获取推荐引擎单例"""
    global _recommendation_engine
    if _recommendation_engine is None:
        # 使用相对路径定位数据文件
        backend_dir = Path(os.path.dirname(os.path.abspath(__file__))).parent.parent
        entities_path = backend_dir / '..' / 'data' / 'processed' / 'standardized_entities.json'
        if not entities_path.exists():
            entities_path = Path(__file__).parent.parent.parent.parent / 'data' / 'processed' / 'standardized_entities.json'
        entities = RecommendationEngine.load_entities(str(entities_path))
        _recommendation_engine = RecommendationEngine(entities)
    return _recommendation_engine


@router.post("/recommendations/next-pick", response_model=RecommendationResponse)
async def next_pick_recommendations(request: RecommendationRequest) -> RecommendationResponse:
    """
    获取下一个推荐技能
    
    输入：
    - draft_state: 当前游戏状态
    - preferences: 5维偏好（可选）
    - top_n: 返回前N个推荐
    
    输出：
    - recommendations: 推荐列表（含分项得分、证据、风险）
    """
    try:
        engine = get_recommendation_engine()
        
        # 使用请求中的偏好，如果未提供则使用默认
        prefs = request.preferences or PreferenceDimensions()
        
        # 生成推荐
        recommendations = engine.recommend(
            draft_state=request.draft_state,
            preferences=prefs,
            top_n=request.top_n,
        )
        
        logger.info(f"生成 {len(recommendations)} 个推荐")
        
        return RecommendationResponse(
            success=True,
            recommendations=recommendations,
        )
    
    except Exception as e:
        logger.error(f"推荐接口异常: {e}")
        return RecommendationResponse(
            success=False,
            error=str(e),
        )
