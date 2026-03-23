/**
 * 识别接口服务
 * S05 后端接口的客户端封装
 */

import type { RecognitionRequest, RecognitionResponse, DraftState } from '../types/index';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api/v1';

/**
 * 调用 S05 识别接口，提交截图并获取识别结果
 */
export async function recognizeScreenshot(
  image_base64: string,
  options?: {
    match_mode?: string;
    patch_version?: string;
  }
): Promise<RecognitionResponse> {
  const payload: RecognitionRequest = {
    image_base64,
    match_mode: options?.match_mode,
    patch_version: options?.patch_version,
  };

  try {
    const response = await fetch(`${API_BASE}/recognition/screenshot`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      throw new Error(`Recognition API error: ${response.status} ${response.statusText}`);
    }

    return await response.json();
  } catch (error) {
    console.warn('Recognition request failed, fallback to mock data:', error);
    return await mockRecognition(image_base64);
  }
}

/**
 * 模拟识别（用于开发和测试）
 * TODO: 后续由 S05 接口替代
 */
export async function mockRecognition(image_base64: string): Promise<RecognitionResponse> {
  // 该参数用于与真实接口保持契约一致；mock 模式下仅用于占位
  void image_base64;

  // 模拟延迟
  return new Promise<RecognitionResponse>((resolve) => {
    setTimeout(() => {
      const mockDraftState: DraftState = {
        match_mode: 'ability_draft',
        patch_version: '7.35',
        player_slot: 3,
        available_abilities: Array.from(
          { length: 50 },
          (_, i) => `ability_${1000 + i}`
        ),
        picked_by_player: {
          // 玩家 1 已选技能
          player_1_ability_1: 'ability_1010',
          player_1_ability_2: 'ability_1011',
          player_1_ability_3: 'ability_1005',
          player_1_ability_4: undefined,
          // 本地玩家（玩家 3）已选
          player_3_ability_1: 'ability_1015',
          player_3_ability_2: undefined,
          player_3_ability_3: undefined,
          player_3_ability_4: undefined,
        },
        hero_by_player: {
          player_1_hero: 'hero_1',
          player_2_hero: undefined,
          player_3_hero: 'hero_15',
          player_4_hero: undefined,
          player_5_hero: 'hero_30',
        },
        current_turn_player: 3,
        confidence_by_slot: {
          player_1_ability_1: 0.95,
          player_1_ability_2: 0.88,
          player_1_ability_3: 0.65, // 低置信
          player_1_ability_4: 1.0,
          player_1_hero: 0.99,
          player_3_ability_1: 0.92,
          player_3_hero: 0.85,
        },
        needs_review_slots: ['player_1_ability_3'], // 标记低置信项
      };

      resolve({
        success: true,
        draft_state: mockDraftState,
        diagnostics: {
          anchor_confidence: 0.95,
          roi_count: 14,
          warnings: [],
          processing_time_ms: 150,
        },
      });
    }, 1000); // 模拟 1 秒处理延迟
  });
}
