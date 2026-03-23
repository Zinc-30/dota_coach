/**
 * 确认页四区块容器
 * 展示：候选技能池、已选技能、英雄、当前轮次
 */

import React, { useState } from 'react';
import type { DraftState, SlotKey, SearchResult } from '../types/index';
import { ConfidenceBadge } from './ConfidenceBadge';
import { EntityPicker } from './EntityPicker';

interface ConfirmationBoardProps {
  draftState: DraftState;
  onDraftStateChange: (draftState: DraftState) => void;
  onConfirm: () => void;
}

export const ConfirmationBoard: React.FC<ConfirmationBoardProps> = ({
  draftState,
  onDraftStateChange,
  onConfirm,
}) => {
  const [selectedSlotForReview, setSelectedSlotForReview] = useState<SlotKey | null>(null);

  const handleEntitySelect = (slotKey: SlotKey, entity: SearchResult) => {
    const updatedDraftState = { ...draftState };

    // 根据 slot_key 类型更新对应位置
    if (slotKey.includes('hero')) {
      updatedDraftState.hero_by_player[slotKey] = entity.entity_id;
    } else if (slotKey.includes('ability')) {
      updatedDraftState.picked_by_player[slotKey] = entity.entity_id;
    }

    // 更新置信度为高（用户已确认）
    updatedDraftState.confidence_by_slot[slotKey] = 0.99;

    // 从需要审查列表移除
    updatedDraftState.needs_review_slots = updatedDraftState.needs_review_slots.filter(
      (s) => s !== slotKey
    );

    onDraftStateChange(updatedDraftState);
    setSelectedSlotForReview(null);
  };

  // 获取实体名称（用于显示）
  const getEntityName = (entityId?: string): string => {
    if (!entityId || entityId === 'unknown') return '未识别';
    // TODO: 后续由 S01 标准化数据源提供
    const mockNameMap: Record<string, string> = {
      'hero_1': '反魔法',
      'hero_15': '斧王',
      'hero_30': '刺背',
      'ability_1010': '闪烁',
      'ability_1011': '法力盾',
      'ability_1005': '魔法护盾',
      'ability_1015': '火焰喷射',
    };
    return mockNameMap[entityId] || entityId;
  };

  return (
    <div className="confirmation-board">
      <div className="board-header">
        <h1>确认草稿状态</h1>
        <div className="match-info">
          版本 {draftState.patch_version} • 玩家位 {draftState.player_slot}
        </div>
      </div>

      <div className="board-layout">
        {/* 区块 1: 候选技能池 */}
        <div className="section candidate-pool">
          <h2 className="section-title">
            候选技能池 ({draftState.available_abilities.length} 项)
          </h2>
          <div className="pool-grid">
            {draftState.available_abilities.map((abilityId, index) => (
              <div key={`${abilityId}-${index}`} className="pool-card">
                <div className="ability-icon">🎯</div>
                <div className="ability-name">{getEntityName(abilityId)}</div>
              </div>
            ))}
          </div>
        </div>

        {/* 区块 2: 已选技能（按玩家） */}
        <div className="section picked-abilities">
          <h2 className="section-title">已选技能</h2>
          <div className="picked-list">
            {Array.from({ length: 10 }, (_, i) => {
              const playerId = i + 1;
              const slots = [1, 2, 3, 4].map((abilityIndex) => {
                const slotKey = `player_${playerId}_ability_${abilityIndex}`;
                const entityId = draftState.picked_by_player[slotKey];
                const confidence = draftState.confidence_by_slot[slotKey] || 1.0;
                const needsReview = draftState.needs_review_slots.includes(slotKey);

                return {
                  slotKey,
                  entityId,
                  confidence,
                  needsReview,
                };
              });

              return (
                <div key={`player-${playerId}`} className="player-ability-group">
                  <div className="player-label">玩家 {playerId}</div>
                  <div className="ability-slots">
                    {slots.map((slot) => (
                      <button
                        key={slot.slotKey}
                        className={`ability-slot ${slot.needsReview ? 'needs-review' : ''}`}
                        onClick={() => setSelectedSlotForReview(slot.slotKey)}
                        title={`点击修正 (置信度: ${Math.round(slot.confidence * 100)}%)`}
                      >
                        <div className="slot-content">
                          <div className="slot-name">{getEntityName(slot.entityId)}</div>
                          {slot.needsReview && (
                            <div className="review-indicator">⚠️</div>
                          )}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* 区块 3: 英雄显示 */}
        <div className="section hero-display">
          <h2 className="section-title">英雄选择</h2>
          <div className="hero-list">
            {Array.from({ length: 10 }, (_, i) => {
              const playerId = i + 1;
              const slotKey = `player_${playerId}_hero`;
              const heroId = draftState.hero_by_player[slotKey];
              const confidence = draftState.confidence_by_slot[slotKey] || 1.0;
              const needsReview = draftState.needs_review_slots.includes(slotKey);

              return (
                <div key={slotKey} className="hero-item">
                  <div className="hero-label">玩家 {playerId}</div>
                  <button
                    className={`hero-card ${needsReview ? 'needs-review' : ''}`}
                    onClick={() => setSelectedSlotForReview(slotKey)}
                  >
                    <div className="hero-icon">👤</div>
                    <div className="hero-name">{getEntityName(heroId)}</div>
                    {needsReview && <div className="review-badge">待确认</div>}
                  </button>
                  {confidence < 1.0 && (
                    <div style={{ marginTop: '8px' }}>
                      <ConfidenceBadge confidence={confidence} needsReview={needsReview} />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* 区块 4: 当前轮次 */}
        <div className="section current-round">
          <h2 className="section-title">当前轮次</h2>
          <div className="round-info">
            <div className="round-card">
              <div className="round-label">轮到玩家</div>
              <div className="round-value">{draftState.current_turn_player}</div>
            </div>
            {draftState.needs_review_slots.length > 0 && (
              <div className="review-summary">
                <h3>需要确认的项目</h3>
                <ul>
                  {draftState.needs_review_slots.map((slotKey) => (
                    <li key={slotKey}>
                      <button
                        className="review-link"
                        onClick={() => setSelectedSlotForReview(slotKey)}
                      >
                        {slotKey}
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 确认按钮 */}
      <div className="board-footer">
        <button
          className="confirm-btn"
          onClick={onConfirm}
          disabled={draftState.needs_review_slots.length > 0}
          title={
            draftState.needs_review_slots.length > 0
              ? `还有 ${draftState.needs_review_slots.length} 项需要确认`
              : '确认状态并进入推荐页'
          }
        >
          {draftState.needs_review_slots.length > 0
            ? `确认 (还有 ${draftState.needs_review_slots.length} 项)`
            : '确认并查看推荐'}
        </button>
      </div>

      {/* 修正编辑框 */}
      {selectedSlotForReview && (
        <EntityPicker
          entityType={selectedSlotForReview.includes('hero') ? 'hero' : 'ability'}
          currentEntity={
            selectedSlotForReview.includes('hero')
              ? {
                  entity_id: draftState.hero_by_player[selectedSlotForReview] || '',
                  entity_type: 'hero',
                  canonical_name_en: getEntityName(
                    draftState.hero_by_player[selectedSlotForReview]
                  ),
                  canonical_name_zh: getEntityName(
                    draftState.hero_by_player[selectedSlotForReview]
                  ),
                  matched_by: 'exact',
                  score: 1.0,
                }
              : {
                  entity_id: draftState.picked_by_player[selectedSlotForReview] || '',
                  entity_type: 'ability',
                  canonical_name_en: getEntityName(
                    draftState.picked_by_player[selectedSlotForReview]
                  ),
                  canonical_name_zh: getEntityName(
                    draftState.picked_by_player[selectedSlotForReview]
                  ),
                  matched_by: 'exact',
                  score: 1.0,
                }
          }
          onSelect={(entity) => handleEntitySelect(selectedSlotForReview, entity)}
          onClose={() => setSelectedSlotForReview(null)}
        />
      )}

      <style>{`
        .confirmation-board {
          display: flex;
          flex-direction: column;
          height: 100vh;
          background: #f5f5f5;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
            'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue', sans-serif;
        }

        .board-header {
          background: #1e3c72;
          color: white;
          padding: 20px;
          text-align: center;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }

        .board-header h1 {
          margin: 0 0 8px 0;
          font-size: 24px;
          font-weight: 700;
        }

        .match-info {
          font-size: 12px;
          opacity: 0.9;
        }

        .board-layout {
          flex: 1;
          overflow-y: auto;
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 16px;
          padding: 20px;
        }

        @media (max-width: 1200px) {
          .board-layout {
            grid-template-columns: 1fr;
          }
        }

        .section {
          background: white;
          border-radius: 8px;
          padding: 16px;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        }

        .section-title {
          margin: 0 0 16px 0;
          font-size: 14px;
          font-weight: 600;
          color: #333;
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }

        .candidate-pool {
          grid-column: 1 / -1;
        }

        .pool-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
          gap: 8px;
        }

        .pool-card {
          display: flex;
          flex-direction: column;
          align-items: center;
          padding: 12px 8px;
          background: #f9f9f9;
          border: 1px solid #e0e0e0;
          border-radius: 6px;
          font-size: 11px;
          text-align: center;
          transition: all 0.2s;
        }

        .pool-card:hover {
          border-color: #2a5298;
          background: #e3f2fd;
        }

        .ability-icon {
          font-size: 24px;
          margin-bottom: 4px;
        }

        .ability-name {
          color: #666;
          word-break: break-word;
        }

        .picked-abilities {
          grid-column: 1 / -1;
        }

        .picked-list {
          display: grid;
          gap: 12px;
        }

        .player-ability-group {
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .player-label {
          width: 60px;
          font-size: 12px;
          font-weight: 600;
          color: #666;
        }

        .ability-slots {
          display: flex;
          gap: 6px;
          flex: 1;
        }

        .ability-slot {
          flex: 1;
          padding: 8px;
          background: #f9f9f9;
          border: 2px solid #e0e0e0;
          border-radius: 6px;
          cursor: pointer;
          font-size: 12px;
          transition: all 0.2s;
          font-family: inherit;
          min-height: 50px;
          display: flex;
          flex-direction: column;
          justify-content: center;
        }

        .ability-slot:hover {
          border-color: #2a5298;
          background: #e3f2fd;
        }

        .ability-slot.needs-review {
          border-color: #ef4444;
          background: #fee2e2;
        }

        .slot-content {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 4px;
        }

        .slot-name {
          word-break: break-word;
          max-width: 100%;
        }

        .review-indicator {
          font-size: 14px;
        }

        .hero-display {
        }

        .hero-list {
          display: grid;
          gap: 12px;
        }

        .hero-item {
          display: flex;
          flex-direction: column;
        }

        .hero-label {
          font-size: 11px;
          color: #999;
          margin-bottom: 6px;
          text-transform: uppercase;
          font-weight: 600;
        }

        .hero-card {
          display: flex;
          flex-direction: column;
          align-items: center;
          padding: 12px;
          background: #f9f9f9;
          border: 2px solid #e0e0e0;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.2s;
          font-family: inherit;
          position: relative;
        }

        .hero-card:hover {
          border-color: #2a5298;
          background: #e3f2fd;
        }

        .hero-card.needs-review {
          border-color: #ef4444;
          background: #fee2e2;
        }

        .hero-icon {
          font-size: 32px;
          margin-bottom: 8px;
        }

        .hero-name {
          font-size: 14px;
          font-weight: 600;
          text-align: center;
          word-break: break-word;
        }

        .review-badge {
          position: absolute;
          top: 4px;
          right: 4px;
          background: #ef4444;
          color: white;
          font-size: 10px;
          font-weight: 600;
          padding: 2px 6px;
          border-radius: 3px;
        }

        .current-round {
        }

        .round-info {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }

        .round-card {
          display: flex;
          flex-direction: column;
          align-items: center;
          padding: 20px;
          background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
          color: white;
          border-radius: 8px;
        }

        .round-label {
          font-size: 12px;
          opacity: 0.9;
          margin-bottom: 8px;
        }

        .round-value {
          font-size: 32px;
          font-weight: 700;
        }

        .review-summary {
          background: #fff3cd;
          border: 1px solid #ffc107;
          border-radius: 6px;
          padding: 12px;
        }

        .review-summary h3 {
          margin: 0 0 8px 0;
          font-size: 12px;
          font-weight: 600;
          color: #cc7700;
          text-transform: uppercase;
        }

        .review-summary ul {
          margin: 0;
          padding-left: 20px;
          font-size: 12px;
        }

        .review-summary li {
          margin: 4px 0;
          color: #333;
        }

        .review-link {
          background: none;
          border: none;
          color: #cc7700;
          text-decoration: underline;
          cursor: pointer;
          font-size: 12px;
          font-family: inherit;
          font-weight: 600;
        }

        .review-link:hover {
          color: #b34400;
        }

        .board-footer {
          padding: 20px;
          background: white;
          border-top: 1px solid #e0e0e0;
          display: flex;
          justify-content: center;
        }

        .confirm-btn {
          padding: 12px 32px;
          font-size: 14px;
          font-weight: 600;
          color: white;
          background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
          border: none;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.2s;
          font-family: inherit;
          min-width: 200px;
        }

        .confirm-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(42, 82, 152, 0.3);
        }

        .confirm-btn:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }
      `}</style>
    </div>
  );
};
