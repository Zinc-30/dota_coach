# S01：OpenDota 数据拉取与标准化

## 目标
构建本地可复用的数据基础：英雄与技能的统一实体模型。

## 输入
- OpenDota abilities 常量
- OpenDota heroes 常量

## 输出
- 标准化实体数据（至少包含 hero/ability）
- 统一字段：
  - `entity_id`
  - `entity_type`
  - `canonical_name_en`
  - `canonical_name_zh`
  - `aliases`
  - `search_tokens`
  - `patch_version`

## 约束
- 仅使用 OpenDota 作为首个数据源
- 不引入云端依赖

## DoD（完成定义）
1. 技能与英雄都能产出标准化记录。
2. 无重复 `entity_id`。
3. 至少给出 20 个中文常见名/别名示例。
4. 输出示例可被 S02 直接消费。

## 验收证据
- 实体数据样例（json 片段）
- 去重与字段完整性检查结果

## 交接给
- S02（检索服务）
- S04（图标匹配映射）
- S08（推荐器输入）
