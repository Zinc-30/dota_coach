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
      // 与 standardized_entities.json 中真实 ID 对齐，便于中文名 + Steam 图标联调
      const mockPool48 = [
        'ability_axe_culling_blade',
        'ability_gyrocopter_call_down',
        'ability_muerta_pierce_the_veil',
        'ability_rattletrap_hookshot',
        'ability_pudge_dismember',
        'ability_crystal_maiden_freezing_field',
        'ability_antimage_blink',
        'ability_antimage_mana_break',
        'ability_antimage_spell_shield',
        'ability_antimage_counterspell',
        'ability_axe_berserkers_call',
        'ability_axe_battle_hunger',
        'ability_gyrocopter_rocket_barrage',
        'ability_gyrocopter_homing_missile',
        'ability_gyrocopter_flak_cannon',
        'ability_gyrocopter_side_gunner',
        'ability_gyrocopter_lock_on',
        'ability_gyrocopter_chop_shop',
        'ability_muerta_dead_shot',
        'ability_muerta_the_calling',
        'ability_muerta_gunslinger',
        'ability_muerta_ofrenda',
        'ability_muerta_supernatural',
        'ability_muerta_grave_tracker',
        'ability_rattletrap_battery_assault',
        'ability_rattletrap_power_cogs',
        'ability_rattletrap_rocket_flare',
        'ability_rattletrap_jetpack',
        'ability_rattletrap_overclocking',
        'ability_rattletrap_armor_power',
        'ability_pudge_meat_hook',
        'ability_pudge_rot',
        'ability_pudge_flesh_heap',
        'ability_crystal_maiden_crystal_nova',
        'ability_crystal_maiden_frostbite',
        'ability_crystal_maiden_brilliance_aura',
        'ability_crystal_maiden_let_it_go',
        'ability_axe_counter_helix',
        'ability_axe_one_man_army',
        'ability_muerta_ofrenda_destroy',
        'ability_muerta_grave_visitation',
        'ability_muerta_parting_shot',
        'ability_pudge_eject',
        'ability_crystal_maiden_crystal_clone',
        'ability_crystal_maiden_freezing_field_stop',
        'ability_crystal_maiden_blueheart_floe',
        'ability_rattletrap_jetpack_toggle',
        'ability_tiny_toss',
        'ability_pudge_innate_graft_flesh',
      ];

      const mockDraftState: DraftState = {
        match_mode: 'ability_draft',
        patch_version: '7.35',
        player_slot: 3,
        available_abilities: mockPool48,
        picked_by_player: {
          player_1_ability_1: 'ability_antimage_blink',
          player_1_ability_2: 'ability_axe_berserkers_call',
          player_1_ability_3: 'ability_gyrocopter_rocket_barrage',
          player_1_ability_4: undefined,
          player_3_ability_1: 'ability_muerta_dead_shot',
          player_3_ability_2: undefined,
          player_3_ability_3: undefined,
          player_3_ability_4: undefined,
          player_8_ability_1: 'ability_rattletrap_battery_assault',
          player_9_ability_1: 'ability_gyrocopter_flak_cannon',
        },
        hero_by_player: {
          player_1_hero: 'hero_anti_mage',
          player_2_hero: undefined,
          player_3_hero: 'hero_axe',
          player_4_hero: undefined,
          player_5_hero: 'hero_bristleback',
          player_8_hero: 'hero_gyrocopter',
          player_9_hero: 'hero_muerta',
          player_10_hero: 'hero_clockwerk',
        },
        current_turn_player: 3,
        confidence_by_slot: {
          player_1_ability_1: 0.95,
          player_1_ability_2: 0.88,
          player_1_ability_3: 0.65,
          player_1_ability_4: 1.0,
          player_1_hero: 0.99,
          player_3_ability_1: 0.92,
          player_3_hero: 0.85,
        },
        needs_review_slots: ['player_1_ability_3'],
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
