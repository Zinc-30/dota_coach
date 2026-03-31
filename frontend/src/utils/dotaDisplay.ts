/**
 * DOTA2 展示文案与 Steam CDN 图标地址（与后端 entities.resolve 逻辑对齐）
 */

export function steamHeroIconUrl(entityId: string): string {
  if (!entityId.startsWith('hero_')) return '';
  const key = entityId.slice('hero_'.length);
  return `https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes/${key}.png`;
}

export function steamAbilityIconUrl(entityId: string): string {
  if (!entityId.startsWith('ability_')) return '';
  const key = entityId.slice('ability_'.length);
  return `https://cdn.cloudflare.steamstatic.com/apps/dota2/images/abilities/${key}_lg.png`;
}

/** 优先展示可读中文名；去掉「(待补充)」；无中文时回退英文 */
export function formatEntityLabel(zh: string, en: string): string {
  const cleaned = (zh || '').replace(/\(待补充\)\s*$/g, '').trim();
  if (/[\u4e00-\u9fff]/.test(cleaned)) return cleaned;
  if (cleaned.length > 0) return cleaned;
  return (en || '').trim() || '未知';
}

export function slotKeyLabel(slotKey: string): string {
  const m = slotKey.match(/^player_(\d+)_ability_(\d+)$/);
  if (m) return `玩家 ${m[1]} · 技能槽 ${m[2]}`;
  const h = slotKey.match(/^player_(\d+)_hero$/);
  if (h) return `玩家 ${h[1]} · 英雄`;
  const c = slotKey.match(/^candidate_pool_(\d+)$/);
  if (c) return `候选池 · #${c[1]}`;
  return slotKey;
}
