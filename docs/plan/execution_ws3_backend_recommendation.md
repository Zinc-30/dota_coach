# WS3：后端与推荐引擎（OpenDota 优先）

## 1. 目标

- 提供识别确认后的推荐 API
- 输出 TopN + 细节解释（分项得分、证据、风险）
- 仅依赖本地数据与 OpenDota

---

## 2. 任务拆分

## T1. 数据准备
- 拉取 OpenDota 常量与可用统计
- 构建本地可查询表：
  - `ability_strength`
  - `ability_synergy`（初版可简化）

## T2. 推荐打分器（v1）
- 总分组成：
  - 基础强度分
  - 与已选技能协同分
  - 5维偏好匹配分
  - 风险惩罚分
- 支持输入缺失（如 hero unknown）

## T3. 解释生成（细节优先）
- 每个候选返回：
  - `score_breakdown`
  - `evidence`（样本量、版本、来源）
  - `reasoning` / `risks` / `fallback`

## T4. API 实现
- `POST /api/v1/recognition/screenshot`
- `POST /api/v1/draft/confirm`
- `POST /api/v1/recommendations/next-pick`
- `GET /api/v1/entities/search`

---

## 3. 验收标准

- 同一输入状态下推荐结果稳定（可复现）
- 返回结构包含完整解释字段
- 输入有 unknown 时也能输出结果

---

## 4. 风险与对策

- 风险：OpenDota 统计粒度不足
  - 对策：先保证主流程可用，后续再接更细统计源
- 风险：小样本误导
  - 对策：分项里显示样本量并做置信度衰减
