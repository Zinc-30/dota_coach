# S02：实体检索与别名匹配服务

## 目标
实现 hero/ability 统一检索能力，支持中英、缩写、常用名。

## 输入
- S01 输出的标准化实体数据

## 输出
- 搜索接口：`GET /api/v1/entities/search`
- 支持参数：`q`, `type`, `limit`
- 返回字段：`entity_id`, `canonical_name_en`, `canonical_name_zh`, `matched_by`, `score`

## 约束
- 本地检索，响应稳定
- 排序策略：精确 > 前缀 > 模糊

## DoD（完成定义）
1. 以下查询都可命中：英文全名、中文名、缩写、俗称。
2. `type=hero|ability|all` 三种行为正确。
3. 结果顺序符合排序策略。
4. 接口可被前端修正器直接调用。

## 验收证据
- 查询样例集合（至少 20 条）
- 每类匹配策略的返回示例

## 交接给
- S07（确认页修正组件）
