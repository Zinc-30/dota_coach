/**
 * 确认页：布局接近 DOTA2 Ability Draft（天辉 | 技能池 | 夜魇）
 */

import React, { useEffect, useMemo, useState } from 'react';
import type { DraftState, SlotKey, SearchResult } from '../types/index';
import { EntityPicker } from './EntityPicker';
import { DotaEntityIcon } from './DotaEntityIcon';
import { resolveEntities } from '../services/entityResolveApi';
import type { ResolvedEntityDisplay } from '../types/index';
import { formatEntityLabel, slotKeyLabel } from '../utils/dotaDisplay';
import { ENTITY_ZH_OVERRIDE } from '../data/entityZhOverrides';

interface ConfirmationBoardProps {
  draftState: DraftState;
  onDraftStateChange: (draftState: DraftState) => void;
  onConfirm: () => void;
}

function toSearchResult(r: ResolvedEntityDisplay): SearchResult {
  const zh =
    ENTITY_ZH_OVERRIDE[r.entity_id] ?? formatEntityLabel(r.canonical_name_zh, r.canonical_name_en);
  return {
    entity_id: r.entity_id,
    entity_type: r.entity_type,
    canonical_name_en: r.canonical_name_en,
    canonical_name_zh: zh,
    matched_by: 'exact',
    score: 1.0,
  };
}

export const ConfirmationBoard: React.FC<ConfirmationBoardProps> = ({
  draftState,
  onDraftStateChange,
  onConfirm,
}) => {
  const [selectedSlotForReview, setSelectedSlotForReview] = useState<SlotKey | null>(null);
  const [resolved, setResolved] = useState<Map<string, ResolvedEntityDisplay>>(new Map());

  const allEntityIds = useMemo(() => {
    const ids: string[] = [...draftState.available_abilities];
    Object.values(draftState.picked_by_player).forEach((id) => {
      if (id) ids.push(id);
    });
    Object.values(draftState.hero_by_player).forEach((id) => {
      if (id) ids.push(id);
    });
    return ids;
  }, [draftState]);

  useEffect(() => {
    let cancelled = false;
    resolveEntities(allEntityIds).then((m) => {
      if (!cancelled) setResolved(m);
    });
    return () => {
      cancelled = true;
    };
  }, [allEntityIds]);

  const labelOf = (entityId?: string): string => {
    if (!entityId || entityId === 'unknown') return '—';
    if (ENTITY_ZH_OVERRIDE[entityId]) return ENTITY_ZH_OVERRIDE[entityId];
    const r = resolved.get(entityId);
    if (r) return formatEntityLabel(r.canonical_name_zh, r.canonical_name_en);
    return entityId;
  };

  const handleEntitySelect = (slotKey: SlotKey, entity: SearchResult) => {
    const updatedDraftState = { ...draftState };

    if (slotKey.includes('hero')) {
      updatedDraftState.hero_by_player[slotKey] = entity.entity_id;
    } else if (slotKey.includes('ability')) {
      updatedDraftState.picked_by_player[slotKey] = entity.entity_id;
    }

    updatedDraftState.confidence_by_slot[slotKey] = 0.99;
    updatedDraftState.needs_review_slots = updatedDraftState.needs_review_slots.filter((s) => s !== slotKey);

    onDraftStateChange(updatedDraftState);
    setSelectedSlotForReview(null);
  };

  const ults = draftState.available_abilities.slice(0, 12);
  const standards = draftState.available_abilities.slice(12, 48);
  const standardCells = Array.from({ length: 36 }, (_, i) => standards[i] ?? null);

  const pickerCurrent = (slotKey: SlotKey): SearchResult | undefined => {
    const id = slotKey.includes('hero')
      ? draftState.hero_by_player[slotKey]
      : draftState.picked_by_player[slotKey];
    if (!id) {
      return {
        entity_id: '',
        entity_type: slotKey.includes('hero') ? 'hero' : 'ability',
        canonical_name_en: '',
        canonical_name_zh: '未选择',
        matched_by: 'exact',
        score: 0,
      };
    }
    const r = resolved.get(id);
    if (r) return toSearchResult(r);
    return {
      entity_id: id,
      entity_type: id.startsWith('hero_') ? 'hero' : 'ability',
      canonical_name_en: id,
      canonical_name_zh: id,
      matched_by: 'exact',
      score: 1.0,
    };
  };

  const renderPlayerPanel = (playerId: number) => {
    const isMe = draftState.player_slot === playerId;
    const isTurn = draftState.current_turn_player === playerId;
    const heroKey = `player_${playerId}_hero` as SlotKey;
    const heroId = draftState.hero_by_player[heroKey];
    const heroRes = heroId ? resolved.get(heroId) : undefined;
    const heroNeeds = draftState.needs_review_slots.includes(heroKey);

    const slots = [1, 2, 3, 4].map((i) => {
      const slotKey = `player_${playerId}_ability_${i}` as SlotKey;
      const eid = draftState.picked_by_player[slotKey];
      const needs = draftState.needs_review_slots.includes(slotKey);
      const abRes = eid ? resolved.get(eid) : undefined;
      return { slotKey, eid, needs, abRes };
    });

    return (
      <div
        key={`p-${playerId}`}
        className={`ad-player-panel ${isMe ? 'is-local' : ''} ${isTurn ? 'is-turn' : ''}`}
      >
        <div className="ad-player-head">
          <span className="ad-slot-pill">#{playerId}</span>
          {isMe && <span className="ad-you">你</span>}
          {isTurn && <span className="ad-turn">当前回合</span>}
        </div>
        <button
          type="button"
          className={`ad-hero-btn ${heroNeeds ? 'needs-review' : ''}`}
          onClick={() => setSelectedSlotForReview(heroKey)}
        >
          <DotaEntityIcon
            iconUrl={heroRes?.icon_url}
            fallbackText={labelOf(heroId)}
            size={56}
          />
          <span className="ad-hero-name">{labelOf(heroId)}</span>
        </button>
        <div className="ad-ability-row">
          {slots.map((s) => (
            <button
              key={s.slotKey}
              type="button"
              className={`ad-ability-cell ${s.needs ? 'needs-review' : ''}`}
              onClick={() => setSelectedSlotForReview(s.slotKey)}
              title={`${slotKeyLabel(s.slotKey)} · 点击修正`}
            >
              <DotaEntityIcon
                iconUrl={s.abRes?.icon_url}
                fallbackText={s.eid ? labelOf(s.eid) : '—'}
                size={40}
              />
              <span className="ad-ab-label">{s.eid ? labelOf(s.eid) : '—'}</span>
            </button>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="confirmation-board ad-theme">
      <header className="ad-header">
        <h1>确认草稿状态</h1>
        <div className="ad-meta">
          <span>版本 {draftState.patch_version}</span>
          <span> · </span>
          <span>你的座位 #{draftState.player_slot}</span>
          <span> · </span>
          <span>轮到 #{draftState.current_turn_player}</span>
        </div>
      </header>

      <div className="ad-arena">
        <aside className="ad-col ad-col-side">
          <div className="ad-team-title radiant">天辉 Radiant</div>
          {[1, 2, 3, 4, 5].map((id) => renderPlayerPanel(id))}
        </aside>

        <main className="ad-col ad-col-center">
          <section className="ad-pool-section">
            <h2 className="ad-pool-h">终极技能</h2>
            <div className="ad-grid-ult">
              {ults.map((aid, idx) => {
                const r = resolved.get(aid);
                return (
                  <div key={`ult-${aid}-${idx}`} className="ad-pool-cell">
                    <DotaEntityIcon iconUrl={r?.icon_url} fallbackText={labelOf(aid)} size={48} />
                    <span className="ad-pool-name">{labelOf(aid)}</span>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="ad-pool-section">
            <h2 className="ad-pool-h">标准技能</h2>
            <div className="ad-grid-std">
              {standardCells.map((aid, idx) => {
                if (!aid) {
                  return <div key={`empty-${idx}`} className="ad-pool-cell empty" />;
                }
                const r = resolved.get(aid);
                return (
                  <div key={`std-${aid}-${idx}`} className="ad-pool-cell">
                    <DotaEntityIcon iconUrl={r?.icon_url} fallbackText={labelOf(aid)} size={40} />
                    <span className="ad-pool-name">{labelOf(aid)}</span>
                  </div>
                );
              })}
            </div>
          </section>

          {draftState.needs_review_slots.length > 0 && (
            <section className="ad-review-box">
              <h3>需确认</h3>
              <ul>
                {draftState.needs_review_slots.map((slotKey) => (
                  <li key={slotKey}>
                    <button type="button" className="ad-review-link" onClick={() => setSelectedSlotForReview(slotKey)}>
                      {slotKeyLabel(slotKey)}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </main>

        <aside className="ad-col ad-col-side">
          <div className="ad-team-title dire">夜魇 Dire</div>
          {[6, 7, 8, 9, 10].map((id) => renderPlayerPanel(id))}
        </aside>
      </div>

      <footer className="ad-footer">
        <button
          type="button"
          className="ad-confirm"
          onClick={onConfirm}
          disabled={draftState.needs_review_slots.length > 0}
          title={
            draftState.needs_review_slots.length > 0
              ? `还有 ${draftState.needs_review_slots.length} 项需确认`
              : '确认并查看推荐'
          }
        >
          {draftState.needs_review_slots.length > 0
            ? `确认 (剩余 ${draftState.needs_review_slots.length} 项)`
            : '确认并查看推荐'}
        </button>
      </footer>

      {selectedSlotForReview && (
        <EntityPicker
          entityType={selectedSlotForReview.includes('hero') ? 'hero' : 'ability'}
          currentEntity={pickerCurrent(selectedSlotForReview)}
          onSelect={(entity) => handleEntitySelect(selectedSlotForReview, entity)}
          onClose={() => setSelectedSlotForReview(null)}
        />
      )}

      <style>{`
        .ad-theme.confirmation-board {
          display: flex;
          flex-direction: column;
          height: 100vh;
          background: linear-gradient(180deg, #0a0e14 0%, #121a22 100%);
          color: #c8cdd3;
          font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
          overflow: hidden;
        }

        .ad-header {
          flex-shrink: 0;
          text-align: center;
          padding: 12px 16px;
          background: rgba(0, 0, 0, 0.35);
          border-bottom: 1px solid #2a3542;
        }
        .ad-header h1 {
          margin: 0 0 4px 0;
          font-size: 18px;
          font-weight: 600;
          color: #e8ecf0;
        }
        .ad-meta {
          font-size: 12px;
          color: #8a9299;
        }

        .ad-arena {
          flex: 1;
          display: flex;
          min-height: 0;
          gap: 10px;
          padding: 10px;
        }

        .ad-col-side {
          width: 200px;
          flex-shrink: 0;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .ad-team-title {
          text-align: center;
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.06em;
          padding: 6px;
          border-radius: 4px;
          margin-bottom: 4px;
        }
        .ad-team-title.radiant {
          background: rgba(74, 222, 128, 0.12);
          color: #86efac;
          border: 1px solid rgba(74, 222, 128, 0.25);
        }
        .ad-team-title.dire {
          background: rgba(248, 113, 113, 0.12);
          color: #fca5a5;
          border: 1px solid rgba(248, 113, 113, 0.25);
        }

        .ad-player-panel {
          background: rgba(20, 28, 36, 0.9);
          border: 1px solid #2a3542;
          border-radius: 6px;
          padding: 8px;
          transition: box-shadow 0.15s, border-color 0.15s;
        }
        .ad-player-panel.is-local {
          border-color: rgba(250, 204, 21, 0.55);
          box-shadow: 0 0 0 1px rgba(250, 204, 21, 0.2);
        }
        .ad-player-panel.is-turn {
          box-shadow: 0 0 12px rgba(250, 204, 21, 0.25);
        }

        .ad-player-head {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-bottom: 6px;
          font-size: 10px;
        }
        .ad-slot-pill {
          background: #1e2832;
          padding: 2px 6px;
          border-radius: 3px;
          color: #9aa3ab;
        }
        .ad-you {
          color: #facc15;
          font-weight: 700;
        }
        .ad-turn {
          color: #fbbf24;
          font-size: 9px;
          margin-left: auto;
        }

        .ad-hero-btn {
          width: 100%;
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 4px;
          padding: 6px;
          margin-bottom: 6px;
          background: #151c24;
          border: 1px solid #2f3d4d;
          border-radius: 4px;
          cursor: pointer;
          color: inherit;
          font: inherit;
        }
        .ad-hero-btn:hover {
          border-color: #4a6a8a;
        }
        .ad-hero-btn.needs-review {
          border-color: #ef4444;
          background: rgba(239, 68, 68, 0.08);
        }
        .ad-hero-name {
          font-size: 11px;
          font-weight: 600;
          text-align: center;
          line-height: 1.25;
          max-width: 100%;
          word-break: break-all;
        }

        .ad-ability-row {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 4px;
        }
        .ad-ability-cell {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 2px;
          padding: 4px 2px;
          min-height: 64px;
          background: #0f1419;
          border: 1px solid #283341;
          border-radius: 3px;
          cursor: pointer;
          color: inherit;
          font: inherit;
        }
        .ad-ability-cell:hover {
          border-color: #3d5266;
        }
        .ad-ability-cell.needs-review {
          border-color: #ef4444;
        }
        .ad-ab-label {
          font-size: 8px;
          line-height: 1.15;
          text-align: center;
          max-width: 100%;
          overflow: hidden;
          text-overflow: ellipsis;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
        }

        .ad-col-center {
          flex: 1;
          min-width: 0;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .ad-pool-section {
          background: rgba(16, 22, 28, 0.95);
          border: 1px solid #2a3542;
          border-radius: 8px;
          padding: 10px;
        }
        .ad-pool-h {
          margin: 0 0 8px 0;
          font-size: 13px;
          font-weight: 700;
          color: #b8c0c8;
        }
        .ad-grid-ult {
          display: grid;
          grid-template-columns: repeat(6, 1fr);
          gap: 6px;
        }
        .ad-grid-std {
          display: grid;
          grid-template-columns: repeat(6, 1fr);
          gap: 5px;
        }
        .ad-pool-cell {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 3px;
          padding: 5px 3px;
          background: #0d1218;
          border: 1px solid #243040;
          border-radius: 4px;
          min-height: 72px;
        }
        .ad-pool-cell.empty {
          opacity: 0.35;
          border-style: dashed;
        }
        .ad-pool-name {
          font-size: 9px;
          text-align: center;
          line-height: 1.2;
          word-break: break-word;
          max-width: 100%;
          color: #9aa3ab;
        }

        .ad-review-box {
          background: rgba(120, 53, 15, 0.2);
          border: 1px solid rgba(251, 191, 36, 0.35);
          border-radius: 6px;
          padding: 8px 12px;
        }
        .ad-review-box h3 {
          margin: 0 0 6px 0;
          font-size: 12px;
          color: #fbbf24;
        }
        .ad-review-box ul {
          margin: 0;
          padding-left: 18px;
          font-size: 12px;
        }
        .ad-review-link {
          background: none;
          border: none;
          color: #fcd34d;
          cursor: pointer;
          text-decoration: underline;
          font: inherit;
          padding: 0;
        }

        .ad-footer {
          flex-shrink: 0;
          padding: 12px;
          display: flex;
          justify-content: center;
          border-top: 1px solid #2a3542;
          background: rgba(0, 0, 0, 0.25);
        }
        .ad-confirm {
          padding: 10px 36px;
          font-size: 14px;
          font-weight: 600;
          color: #0f172a;
          background: linear-gradient(180deg, #facc15 0%, #eab308 100%);
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-family: inherit;
        }
        .ad-confirm:hover:not(:disabled) {
          filter: brightness(1.05);
        }
        .ad-confirm:disabled {
          opacity: 0.45;
          cursor: not-allowed;
        }

        .dota-entity-icon-fallback {
          display: flex;
          align-items: center;
          justify-content: center;
          background: linear-gradient(145deg, #1a2330, #121820);
          border: 1px solid #334155;
          border-radius: 3px;
          color: #94a3b8;
          font-weight: 700;
          flex-shrink: 0;
        }
        .dota-entity-icon-img {
          display: block;
          border-radius: 3px;
          object-fit: cover;
          border: 1px solid #1e293b;
          flex-shrink: 0;
        }

        @media (max-width: 1100px) {
          .ad-arena {
            flex-direction: column;
            overflow-y: auto;
          }
          .ad-col-side {
            width: 100%;
            flex-direction: row;
            flex-wrap: wrap;
          }
          .ad-player-panel {
            width: calc(50% - 6px);
          }
        }
      `}</style>
    </div>
  );
};
