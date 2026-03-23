/**
 * 实体选择/搜索修正组件
 * 用于修正低置信度的槽位识别结果
 */

import React, { useState, useCallback } from 'react';
import { searchEntities } from '../services/entitySearchApi';
import type { SearchResult } from '../types/index';

interface EntityPickerProps {
  entityType: 'hero' | 'ability';
  currentEntity?: SearchResult;
  onSelect: (entity: SearchResult) => void;
  onClose: () => void;
  topCandidates?: SearchResult[]; // 识别出的备选项
}

export const EntityPicker: React.FC<EntityPickerProps> = ({
  entityType,
  currentEntity,
  onSelect,
  onClose,
  topCandidates,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>(topCandidates || []);
  const [isSearching, setIsSearching] = useState(false);

  const handleSearch = useCallback(
    async (query: string) => {
      setSearchQuery(query);
      if (!query.trim()) {
        setSearchResults(topCandidates || []);
        return;
      }

      setIsSearching(true);
      // 优先使用真实 API，网络异常时内部已降级到 mock
      let results = await searchEntities(query, entityType, 10);
      setSearchResults(results);
      setIsSearching(false);
    },
    [entityType, topCandidates]
  );

  const handleSelect = (entity: SearchResult) => {
    onSelect(entity);
    onClose();
  };

  const typeLabel = entityType === 'hero' ? '英雄' : '技能';

  return (
    <div className="entity-picker-overlay">
      <div className="entity-picker-modal">
        <div className="picker-header">
          <h2>选择{typeLabel}</h2>
          <button className="close-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="picker-search">
          <input
            type="text"
            placeholder={`搜索${typeLabel}（支持中文、英文、缩写）`}
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
            autoFocus
          />
          {isSearching && <div className="search-loading">搜索中...</div>}
        </div>

        <div className="picker-results">
          {currentEntity && (
            <div className="results-section">
              <h3>当前选择</h3>
              <div
                className="result-item current"
                onClick={() => handleSelect(currentEntity)}
              >
                <div className="item-name">
                  <div>{currentEntity.canonical_name_zh}</div>
                  <div className="item-en">{currentEntity.canonical_name_en}</div>
                </div>
                <div className="item-badge">当前</div>
              </div>
            </div>
          )}

          {topCandidates && topCandidates.length > 0 && (
            <div className="results-section">
              <h3>识别备选</h3>
              {topCandidates.map((entity) => (
                <div
                  key={entity.entity_id}
                  className="result-item"
                  onClick={() => handleSelect(entity)}
                >
                  <div className="item-name">
                    <div>{entity.canonical_name_zh}</div>
                    <div className="item-en">{entity.canonical_name_en}</div>
                  </div>
                  <div className="item-confidence">
                    {Math.round(entity.score * 100)}%
                  </div>
                </div>
              ))}
            </div>
          )}

          {searchResults.length > 0 && (
            <div className="results-section">
              <h3>搜索结果</h3>
              {searchResults.map((result) => (
                <div
                  key={result.entity_id}
                  className="result-item"
                  onClick={() => handleSelect(result)}
                >
                  <div className="item-name">
                    <div>{result.canonical_name_zh}</div>
                    <div className="item-en">{result.canonical_name_en}</div>
                  </div>
                  <div className="item-matched">
                    {result.matched_by === 'exact' && '精确'}
                    {result.matched_by === 'prefix' && '前缀'}
                    {result.matched_by === 'fuzzy' && '模糊'}
                  </div>
                </div>
              ))}
            </div>
          )}

          {!searchQuery.trim() && searchResults.length === 0 && !topCandidates && (
            <div className="no-results">输入搜索内容或从备选中选择</div>
          )}
        </div>

        <style>{`
          .entity-picker-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
          }

          .entity-picker-modal {
            background: white;
            border-radius: 12px;
            width: 90%;
            max-width: 500px;
            max-height: 80vh;
            display: flex;
            flex-direction: column;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
          }

          .picker-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px;
            border-bottom: 1px solid #f0f0f0;
          }

          .picker-header h2 {
            margin: 0;
            font-size: 18px;
            font-weight: 600;
          }

          .close-btn {
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            opacity: 0.6;
            transition: opacity 0.2s;
          }

          .close-btn:hover {
            opacity: 1;
          }

          .picker-search {
            padding: 16px 20px;
            border-bottom: 1px solid #f0f0f0;
            position: relative;
          }

          .picker-search input {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 6px;
            font-size: 14px;
            font-family: inherit;
          }

          .picker-search input:focus {
            outline: none;
            border-color: #2a5298;
            box-shadow: 0 0 0 2px rgba(42, 82, 152, 0.1);
          }

          .search-loading {
            position: absolute;
            right: 30px;
            top: 50%;
            transform: translateY(-50%);
            font-size: 12px;
            color: #666;
          }

          .picker-results {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
          }

          .results-section {
            margin-bottom: 24px;
          }

          .results-section h3 {
            margin: 0 0 8px 0;
            font-size: 12px;
            font-weight: 600;
            color: #999;
            text-transform: uppercase;
            letter-spacing: 0.5px;
          }

          .result-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px;
            border: 1px solid #f0f0f0;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s;
            margin-bottom: 8px;
          }

          .result-item:hover {
            background: #f9f9f9;
            border-color: #2a5298;
          }

          .result-item.current {
            background: #e3f2fd;
            border-color: #2a5298;
          }

          .item-name {
            flex: 1;
          }

          .item-name div:first-child {
            font-size: 14px;
            font-weight: 600;
            color: #333;
          }

          .item-en {
            font-size: 12px;
            color: #999;
            margin-top: 2px;
          }

          .item-badge {
            font-size: 12px;
            font-weight: 600;
            color: #2a5298;
            background: #e3f2fd;
            padding: 4px 12px;
            border-radius: 4px;
          }

          .item-confidence {
            font-size: 12px;
            font-weight: 600;
            color: #666;
          }

          .item-matched {
            font-size: 11px;
            color: #999;
            background: #f5f5f5;
            padding: 4px 10px;
            border-radius: 4px;
          }

          .no-results {
            text-align: center;
            color: #999;
            padding: 40px 20px;
            font-size: 14px;
          }
        `}</style>
      </div>
    </div>
  );
};
