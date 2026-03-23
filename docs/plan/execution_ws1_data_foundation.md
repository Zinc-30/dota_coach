# WS1：数据基础层（词库 + 状态模型）

## 1. 目标

- 建立统一实体模型（英雄/技能）
- 支持中英/缩写/常用名检索
- 提供 DraftState 标准结构，供识别、前端、推荐共用

---

## 2. 任务拆分

## T1. OpenDota 常量拉取
- 输入：
  - `/api/constants/abilities`
  - `/api/constants/heroes`
- 输出：
  - `data/raw/opendota_abilities.json`
  - `data/raw/opendota_heroes.json`

## T2. 实体标准化
- 规范字段：
  - `entity_id`
  - `entity_type` (`hero`/`ability`)
  - `canonical_name_en`
  - `canonical_name_zh`
  - `aliases`
  - `search_tokens`
  - `patch_version`

## T3. 检索能力
- 排序策略：精确 > 前缀 > 模糊
- 返回字段：`matched_by`, `score`

## T4. DraftState Schema
- 固定字段：
  - `match_mode`, `patch_version`, `player_slot`
  - `available_abilities`, `picked_by_player`, `hero_by_player`
  - `current_turn_player`, `confidence_by_slot`, `needs_review_slots`

---

## 3. 验收标准

- 任意一个技能/英雄都能通过至少一种常用别名检索命中
- 所有模块只存 `entity_id`，不存自由文本名
- Schema 校验可拦截非法状态（重复技能、越界 slot）

---

## 4. 风险与对策

- 风险：别名冲突（同名简称）
  - 对策：同分时按 `entity_type + 常见度` 排序，并要求用户确认
- 风险：版本变更导致名称或图标差异
  - 对策：词库和映射按 patch 分层
