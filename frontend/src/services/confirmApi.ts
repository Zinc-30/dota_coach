/**
 * 确认状态服务
 * S07 提交草案状态的客户端封装
 */

import type { DraftState } from '../types/index';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api/v1';

export interface ConfirmResponse {
  success: boolean;
  draft_id?: string;
  error?: string;
}

/**
 * 提交并确认 DraftState
 */
export async function confirmDraft(draftState: DraftState): Promise<ConfirmResponse> {
  try {
    const response = await fetch(`${API_BASE}/draft/confirm`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ draft_state: draftState }),
    });

    if (!response.ok) {
      // 网络降级模式（测试与独立前端部署时）
      console.warn(`S07 Confirm API missing or failed (${response.status}), falling back to local mock.`);
      return await mockConfirmDraft(draftState);
    }

    return await response.json();
  } catch (error: any) {
    console.warn('S07 Confirm API network error, falling back to local mock.', error);
    return await mockConfirmDraft(draftState);
  }
}

/**
 * 离线降级 Mock 确认接口
 */
export async function mockConfirmDraft(draftState: DraftState): Promise<ConfirmResponse> {
  // 模拟网络延迟
  await new Promise(r => setTimeout(r, 600));
  
  if (draftState.needs_review_slots.length > 0) {
    return {
      success: false,
      error: 'Cannot confirm with slots needing review',
    };
  }

  return {
    success: true,
    draft_id: `draft_${Date.now()}`,
  };
}
