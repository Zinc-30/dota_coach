/**
 * 置信度标记组件
 * S06 确认页的置信度视觉指示器
 */

import React from 'react';
import { getConfidenceLevel, type ConfidenceLevel } from '../types/index';

interface ConfidenceBadgeProps {
  confidence: number;
  needsReview: boolean;
  compact?: boolean; // 紧凑模式（用于卡片内）
}

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({
  confidence,
  needsReview,
  compact = false,
}) => {
  const level = getConfidenceLevel(confidence);
  const percentage = Math.round(confidence * 100);

  const levelConfig: Record<
    ConfidenceLevel,
    { label: string; color: string; bgColor: string; icon: string }
  > = {
    high: {
      label: '高置信度',
      color: '#22c55e',
      bgColor: '#dcfce7',
      icon: '✓',
    },
    medium: {
      label: '中置信度',
      color: '#eab308',
      bgColor: '#fef3c7',
      icon: '!',
    },
    low: {
      label: '低置信度',
      color: '#f97316',
      bgColor: '#ffedd5',
      icon: '⚠',
    },
    critical: {
      label: '极低置信度',
      color: '#ef4444',
      bgColor: '#fee2e2',
      icon: '✕',
    },
  };

  const config = levelConfig[level];

  if (compact) {
    return (
      <span className="confidence-badge-compact" style={{ color: config.color }}>
        {config.icon} {percentage}%
        {needsReview && <span className="review-mark"> 需修正</span>}
      </span>
    );
  }

  return (
    <div className="confidence-badge" style={{ borderColor: config.color, background: config.bgColor }}>
      <div className="badge-header">
        <span className="badge-level" style={{ color: config.color }}>
          {config.icon} {config.label}
        </span>
        <span className="badge-percentage">{percentage}%</span>
      </div>
      <div className="confidence-bar">
        <div
          className="confidence-fill"
          style={{ width: `${confidence * 100}%`, backgroundColor: config.color }}
        ></div>
      </div>
      {needsReview && (
        <div className="review-warning" style={{ color: config.color }}>
          ⚠ 建议人工检查此项
        </div>
      )}

      <style>{`
        .confidence-badge {
          border: 2px solid;
          border-radius: 8px;
          padding: 12px;
          margin-bottom: 8px;
        }

        .badge-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
          font-size: 14px;
          font-weight: 600;
        }

        .badge-level {
          display: flex;
          align-items: center;
          gap: 6px;
        }

        .badge-percentage {
          font-size: 12px;
          opacity: 0.8;
        }

        .confidence-bar {
          width: 100%;
          height: 4px;
          background: rgba(0, 0, 0, 0.1);
          border-radius: 2px;
          overflow: hidden;
          margin-bottom: 8px;
        }

        .confidence-fill {
          height: 100%;
          transition: width 0.3s ease;
        }

        .review-warning {
          font-size: 12px;
          font-weight: 600;
          margin-top: 8px;
        }

        .confidence-badge-compact {
          display: inline-flex;
          align-items: center;
          gap: 4px;
          font-size: 12px;
          font-weight: 600;
          padding: 2px 8px;
          background: rgba(0, 0, 0, 0.05);
          border-radius: 4px;
        }

        .review-mark {
          color: #ef4444;
          font-weight: 700;
        }
      `}</style>
    </div>
  );
};
