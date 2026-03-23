/**
 * 实体搜索服务
 * S02 后端接口的客户端封装，带有基于 S01 标准化数据的降级策略
 */

import type { SearchResponse, SearchResult } from '../types/index';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api/v1';

// 本地缓存数据类型
interface StandardizedEntity {
  entity_id: string;
  entity_type: 'hero' | 'ability';
  canonical_name_en: string;
  canonical_name_zh: string;
  aliases: string[];
  search_tokens: string[];
}

let localEntitiesCache: StandardizedEntity[] | null = null;
let isLoadingLocalData = false;

/**
 * 预加载本地数据（降级使用）
 */
async function loadLocalEntities(): Promise<StandardizedEntity[]> {
  if (localEntitiesCache) return localEntitiesCache;
  if (isLoadingLocalData) {
    // 简单自旋等待加载完成
    while (isLoadingLocalData) {
      await new Promise(r => setTimeout(r, 50));
    }
    return localEntitiesCache || [];
  }
  
  isLoadingLocalData = true;
  try {
    const res = await fetch('/data/standardized_entities.json');
    if (!res.ok) throw new Error('Failed to load local entities');
    const data = await res.json();
    localEntitiesCache = data;
    return data;
  } catch (error) {
    console.error('Failed to load local entities cache:', error);
    return [];
  } finally {
    isLoadingLocalData = false;
  }
}

/**
 * 本地搜索降级实现
 * 根据别名、拼音、search_tokens 等打分排序
 */
async function localSearch(
  query: string,
  type?: 'hero' | 'ability',
  limit: number = 10
): Promise<SearchResult[]> {
  const entities = await loadLocalEntities();
  if (!entities.length) return [];
  
  const q = query.toLowerCase().trim();
  if (!q) return [];

  // 计算打分
  const scoredResults = entities
    .filter(e => !type || e.entity_type === type)
    .map(e => {
      let score = 0;
      let matchedBy = 'none';

      // 精确匹配最高优先级
      if (e.canonical_name_en.toLowerCase() === q || e.canonical_name_zh === q) {
        score = 1.0;
        matchedBy = 'exact';
      } 
      // 别名精确匹配
      else if (e.aliases.some(a => a.toLowerCase() === q)) {
        score = 0.95;
        matchedBy = 'alias_exact';
      }
      // 前缀或包含匹配
      else if (e.canonical_name_en.toLowerCase().includes(q) || e.canonical_name_zh.includes(q)) {
        score = 0.8;
        matchedBy = 'contains';
      }
      // tokens 匹配 (如拼音缩写)
      else if (e.search_tokens && e.search_tokens.some(t => t.toLowerCase() === q)) {
        score = 0.85;
        matchedBy = 'token_exact';
      }
      else if (e.search_tokens && e.search_tokens.some(t => t.toLowerCase().includes(q))) {
        score = 0.7;
        matchedBy = 'token_contains';
      }
      
      return { entity: e, score, matchedBy };
    })
    .filter(item => item.score > 0)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit);

  // 转换为统一格式
  return scoredResults.map(item => ({
    entity_id: item.entity.entity_id,
    entity_type: item.entity.entity_type,
    canonical_name_en: item.entity.canonical_name_en,
    canonical_name_zh: item.entity.canonical_name_zh,
    matched_by: item.matchedBy,
    score: item.score,
  }));
}

/**
 * 搜索实体（优先真实接口，网络异常降级到本地）
 */
export async function searchEntities(
  query: string,
  type?: 'hero' | 'ability',
  limit?: number
): Promise<SearchResult[]> {
  // 如果没有真实网络或用户输入，直接走本地或返回
  if (!query.trim()) return [];
  
  const params = new URLSearchParams();
  params.append('q', query);
  if (type) params.append('type', type);
  if (limit) params.append('limit', String(limit));

  try {
    const response = await fetch(`${API_BASE}/entities/search?${params.toString()}`, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    if (!response.ok) {
      console.warn(`S02 Search API missing or failed (${response.status}), falling back to local search.`);
      return await localSearch(query, type, limit || 10);
    }

    const data: SearchResponse = await response.json();
    return data.results;
  } catch (error) {
    console.warn('S02 Search API network error, falling back to local search.', error);
    return await localSearch(query, type, limit || 10);
  }
}

/**
 * 保留接口用于组件内遗留引用，底层转为走带降级的 searchEntities
 */
export async function mockSearch(
  query: string,
  type?: 'hero' | 'ability'
): Promise<SearchResult[]> {
  return await searchEntities(query, type, 10);
}
