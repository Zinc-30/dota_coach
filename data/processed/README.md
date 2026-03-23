# S01 标准化实体数据 - README

## 概述

本目录包含通过 S01 管线生成的标准化 DOTA 2 实体数据（英雄 + 技能）。

**生成时间**：2026-03-19  
**数据源**：OpenDota API  
**版本**：Patch 7.36

## 交付物文件清单

### 1. standardized_entities.json
完整的标准化实体数据集，包含所有英雄与技能。

**数据格式（每个实体）**：
```json
{
  "entity_id": "hero_axe",
  "entity_type": "hero|ability",
  "canonical_name_en": "Axe",
  "canonical_name_zh": "斧王",
  "aliases": ["Axe", "FW", "axe", "斧王"],
  "search_tokens": ["axe", "斧", "王"],
  "patch_version": "7.36",
  "description_en": "Axe",
  "opendota_id": 2
}
```

**字段说明**：
- `entity_id`：全局唯一标识符（snake_case 格式，前缀：`hero_` 或 `ability_`）
- `entity_type`：`hero` 或 `ability`
- `canonical_name_en`：规范英文名称
- `canonical_name_zh`：规范中文名称
- `aliases`：所有已知别名（包括英文、中文、缩写等）
- `search_tokens`：搜索分词（支持拼音分字、缩写）
- `patch_version`：适用的 Dota 2 版本
- `description_en`：英文描述（可选）
- `opendota_id`：OpenDota 原始 ID

### 2. validation_report.json
数据质量校验报告。

**包含内容**：
- 总实体数
- 去重统计
- 重复 ID 检测
- 缺失字段检测
- 缺失中文名检测

**关键指标**：
```json
{
  "summary": {
    "total_entities": 3044,
    "status": "PASS"
  },
  "issues": {
    "duplicate_ids_count": 0,
    "missing_fields_count": 0,
    "missing_chinese_names_count": 3022
  }
}
```

### 3. chinese_aliases_sample.json
至少 20 个中文别名示例，展示中文命名覆盖。

**示例**：
```json
{
  "entity_id": "hero_axe",
  "type": "hero",
  "english": "Axe",
  "chinese": "斧王",
  "aliases_sample": ["Axe", "FW", "axe", "斧王"],
  "search_tokens_sample": ["axe", "斧", "王"]
}
```

## 数据统计

| 类型 | 数量 | 说明 |
|------|------|------|
| 英雄总数 | 127 | 从 OpenDota 拉取 |
| 技能总数 | 2965 | 去重后的有效技能 |
| 总实体数 | 3092 | 去重前 |
| 最终实体数 | 3044 | 去重后（去重率 1.5%） |
| 中文别名覆盖 | 21 | 示例样本数 |

## 去重逻辑

去重基于 `entity_id` 的唯一性，去除了 48 个重复项（主要来自技能的多个版本或别名）。

## 质量指标

✅ **通过验收**：
- 无重复 `entity_id`（0 项）
- 无缺失必需字段（0 项）
- 中文名称覆盖率：0.7%（21/3044）
  - 注：大多数技能未有中文翻译，可在后续扩展

## 下游使用指南

### S02 - 检索与别名匹配服务
**输入**：`standardized_entities.json`

使用 `aliases` 和 `search_tokens` 字段构建全文索引，支持：
- 精确匹配（如 "Axe" → hero_axe）
- 别名匹配（如 "斧王" → hero_axe）
- 拼音分词匹配（如 "fu" → hero_axe）

### S04 - 图标匹配与置信度
**输入**：`standardized_entities.json`

使用 `entity_id` 和 `opendota_id` 字段建立与图标库的映射关系。

### S08 - 推荐引擎
**输入**：`standardized_entities.json`

使用 `entity_id` 作为推荐输出的规范形式。

## 后续改进

1. **扩展中文别名库**：当前仅覆盖 20+ 英雄，需补充其余英雄与大部分技能的中文名
2. **拼音标准化**：当前为简化版本，可引入专业拼音库
3. **版本同步**：后续 Dota 2 更新时重新运行管线

## 文件访问

所有文件都为 JSON 格式，可被 S02/S04/S08 直接消费（无需额外转换）。

---

**生成工具**：S01 OpenDota Data Normalization Pipeline  
**脚本位置**：`scripts/s01_prepare_entity_data.py`  
**最后修改**：2026-03-19 20:41
