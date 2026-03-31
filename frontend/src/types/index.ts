/**
 * 单一真理源：所有前端类型定义
 * 与后端 S01-S05 数据结构保持同步
 */

// ============================================================================
// 实体类型（来自 S01 数据标准化、S02 搜索）
// ============================================================================

/**
 * 标准化实体（英雄或技能）
 * 来源：S01 OpenDota 数据标准化
 */
export interface Entity {
  entity_id: string; // 唯一标识，格式: "hero_123" 或 "ability_456"
  entity_type: 'hero' | 'ability';
  canonical_name_en: string;
  canonical_name_zh: string;
  aliases: string[]; // 常用别名、缩写、昵称
  search_tokens: string[]; // 分词，用于前缀匹配
  patch_version: string;
  icon_url?: string;
}

/**
 * 搜索结果
 * 来源：S02 实体搜索服务
 */
export interface SearchResult {
  entity_id: string;
  entity_type: 'hero' | 'ability';
  canonical_name_en: string;
  canonical_name_zh: string;
  matched_by: 'exact' | 'prefix' | 'fuzzy';
  score: number; // 0.0 - 1.0
}

/**
 * POST /api/v1/entities/resolve 返回项（及本地降级）
 */
export interface ResolvedEntityDisplay {
  entity_id: string;
  entity_type: 'hero' | 'ability';
  canonical_name_en: string;
  canonical_name_zh: string;
  icon_url: string;
}

// ============================================================================
// 识别输出类型（来自 S03/S04/S05）
// ============================================================================

/**
 * 槽位键标识
 * 格式说明：
 * - 技能池槽位: "candidate_pool_1" 到 "candidate_pool_N"
 * - 已选技能（玩家 1-10）：
 *   - "player_1_ability_1" 到 "player_1_ability_4"
 *   - "player_2_ability_1" 到 "player_10_ability_4"
 * - 英雄: "player_1_hero" 到 "player_10_hero"
 */
export type SlotKey = string;

/**
 * 单槽位识别结果（来自 S04 图标匹配 + S05 组装）
 */
export interface SlotRecognitionResult {
  slot_key: SlotKey;
  entity_id?: string; // 可能为 undefined（空白/unknown）
  confidence: number; // 0.0 - 1.0
  needs_review: boolean; // 低置信或歧义
  top_candidates?: Array<{
    entity_id: string;
    confidence: number;
  }>; // 备选，用于修正UI
}

/**
 * 完整草稿状态（来自 S05 接口）
 * 对应 WS1 T4. DraftState Schema
 */
export interface DraftState {
  match_mode: string; // 例如 "ability_draft"
  patch_version: string;
  player_slot: number; // 1-10，代表本地玩家位置
  available_abilities: string[]; // 候选技能池的 entity_id 列表
  picked_by_player: Record<string, string | undefined>; // slot_key -> entity_id (player_X_ability_Y -> entity_id)
  hero_by_player: Record<string, string | undefined>; // slot_key -> entity_id (player_X_hero -> entity_id)
  current_turn_player: number; // 当前轮到的玩家 (1-10)
  confidence_by_slot: Record<SlotKey, number>; // 每槽位的识别置信度
  needs_review_slots: SlotKey[]; // 需要人工修正的槽位列表
}

/**
 * 识别诊断信息
 * 帮助调试和日志记录
 */
export interface RecognitionDiagnostics {
  anchor_confidence?: number; // 锚点定位置信度
  roi_count?: number; // 识别到的 ROI 数量
  warnings: string[]; // 警告信息列表
  processing_time_ms?: number; // 处理耗时
}

// ============================================================================
// API 请求/响应类型
// ============================================================================

/**
 * S05: POST /api/v1/recognition/screenshot
 * 请求：截图识别
 */
export interface RecognitionRequest {
  image_base64: string; // Base64 编码的截图
  match_mode?: string;
  patch_version?: string;
}

/**
 * S05: POST /api/v1/recognition/screenshot
 * 响应：识别结果
 */
export interface RecognitionResponse {
  success: boolean;
  draft_state?: DraftState;
  diagnostics?: RecognitionDiagnostics;
  error?: string;
}

/**
 * S02: GET /api/v1/entities/search
 * 查询参数: q, type, limit
 * 响应：搜索结果列表
 */
export interface SearchResponse {
  results: SearchResult[];
  total: number;
}

/**
 * S07: POST /api/v1/draft/confirm
 * 请求：确认修正后的状态
 */
export interface ConfirmRequest {
  draft_state: DraftState;
}

/**
 * S07: POST /api/v1/draft/confirm
 * 响应：确认结果
 */
export interface ConfirmResponse {
  success: boolean;
  draft_id?: string;
  error?: string;
}

/**
 * S08: POST /api/v1/recommendations/next-pick
 * 请求：获取推荐
 */
export interface RecommendationRequest {
  draft_state: DraftState;
  preferences?: {
    aggressive: number; // 0-1
    defensive: number; // 0-1
    utility: number; // 0-1
    synergy: number; // 0-1
    counter: number; // 0-1
  };
}

/**
 * 单个推荐项
 */
export interface Recommendation {
  entity_id: string;
  entity_name: string;
  total_score: number; // 总分 0-100
  scores: {
    aggressive: number;
    defensive: number;
    utility: number;
    synergy: number;
    counter: number;
  };
  reasoning: string; // 推理文本
  evidence: string[]; // 证据列表
  risks: string[]; // 风险提示
  ban_if_available?: string[]; // 需要关注的敌方英雄/技能
}

/**
 * S08: POST /api/v1/recommendations/next-pick
 * 响应：推荐列表
 */
export interface RecommendationResponse {
  success: boolean;
  recommendations?: Recommendation[];
  error?: string;
}

// ============================================================================
// UI 状态类型（前端内部）
// ============================================================================

/**
 * 应用全局状态
 */
export interface AppState {
  currentPage: 'paste' | 'confirm' | 'recommendation';
  draftState?: DraftState;
  recognitionLoading: boolean;
  recognitionError?: string;
  selectedForReview?: SlotKey; // 当前打开的修正编辑框
  searchQuery?: string; // 搜索框输入
  recommendations?: Recommendation[];
}

/**
 * 置信度阈值定义（来自 WS2）
 */
export const CONFIDENCE_THRESHOLDS = {
  HIGH: 0.9, // 绿色，安全
  MEDIUM: 0.7, // 黄色，提示
  LOW: 0.5, // 橙色，建议检查
  // 低于 0.5 为红色，强烈修正建议
} as const;

export type ConfidenceLevel = 'high' | 'medium' | 'low' | 'critical';

export function getConfidenceLevel(confidence: number): ConfidenceLevel {
  if (confidence >= CONFIDENCE_THRESHOLDS.HIGH) return 'high';
  if (confidence >= CONFIDENCE_THRESHOLDS.MEDIUM) return 'medium';
  if (confidence >= CONFIDENCE_THRESHOLDS.LOW) return 'low';
  return 'critical';
}

/**
 * 确认页四区块标识
 */
export type ConfirmSectionType =
  | 'candidate_pool'
  | 'picked_abilities'
  | 'hero_display'
  | 'current_round';
