/**
 * 批量解析 entity_id → 中文/英文名 + Steam 图标
 */

import type { ResolvedEntityDisplay } from '../types/index';
import { steamAbilityIconUrl, steamHeroIconUrl } from '../utils/dotaDisplay';

const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000/api/v1';

function rowToDisplay(row: {
  entity_id: string;
  entity_type: string;
  canonical_name_en: string;
  canonical_name_zh: string;
  icon_url: string;
}): ResolvedEntityDisplay {
  return {
    entity_id: row.entity_id,
    entity_type: row.entity_type === 'hero' ? 'hero' : 'ability',
    canonical_name_en: row.canonical_name_en,
    canonical_name_zh: row.canonical_name_zh,
    icon_url: row.icon_url,
  };
}

async function resolveLocalFallback(entityIds: string[]): Promise<Map<string, ResolvedEntityDisplay>> {
  const res = await fetch('/data/standardized_entities.json');
  if (!res.ok) return new Map();
  const all: Array<{
    entity_id: string;
    entity_type: 'hero' | 'ability';
    canonical_name_en: string;
    canonical_name_zh: string;
  }> = await res.json();
  const byId = new Map(all.map((x) => [x.entity_id, x]));
  const m = new Map<string, ResolvedEntityDisplay>();
  for (const id of entityIds) {
    const row = byId.get(id);
    if (row) {
      const icon =
        row.entity_type === 'hero' ? steamHeroIconUrl(id) : steamAbilityIconUrl(id);
      m.set(id, {
        entity_id: id,
        entity_type: row.entity_type,
        canonical_name_en: row.canonical_name_en,
        canonical_name_zh: row.canonical_name_zh,
        icon_url: icon,
      });
    } else {
      const et: 'hero' | 'ability' = id.startsWith('hero_')
        ? 'hero'
        : id.startsWith('ability_')
          ? 'ability'
          : 'ability';
      const icon = et === 'hero' ? steamHeroIconUrl(id) : steamAbilityIconUrl(id);
      m.set(id, {
        entity_id: id,
        entity_type: et,
        canonical_name_en: id,
        canonical_name_zh: id,
        icon_url: icon,
      });
    }
  }
  return m;
}

export async function resolveEntities(entityIds: string[]): Promise<Map<string, ResolvedEntityDisplay>> {
  const unique = [...new Set(entityIds.filter(Boolean))];
  if (unique.length === 0) return new Map();

  try {
    const r = await fetch(`${API_BASE}/entities/resolve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ entity_ids: unique }),
    });
    if (r.ok) {
      const data: { entities: Array<Record<string, string>> } = await r.json();
      const m = new Map<string, ResolvedEntityDisplay>();
      for (const e of data.entities || []) {
        m.set(e.entity_id as string, rowToDisplay(e as any));
      }
      return m;
    }
  } catch (e) {
    console.warn('entities/resolve failed, using local fallback', e);
  }

  return resolveLocalFallback(unique);
}
