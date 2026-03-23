# S08：推荐引擎 v1（5 维偏好 + 细节解释）

## 目标
在确认后的 DraftState 上输出可解释 TopN 推荐。

## 输入
- S01 标准化数据
- 确认后的 DraftState
- 5 维偏好（爆发/控制/生存/机动/发育）

## 输出
- `POST /api/v1/recommendations/next-pick`
- 返回：`recommendations[]`（含分项、证据、风险、备选）

## 约束
- 解释必须细节化，不仅一个总分
- 输入有 `unknown` 时仍可工作

## DoD（完成定义）
1. 返回 TopN 候选与稳定排序。
2. 每项有 `score_breakdown`。
3. 每项有 `evidence`（数据源、样本量、版本）。
4. 每项有 `reasoning`、`risks`、`fallback`。

## 验收证据
- 固定输入状态的推荐响应样例
- 分项得分与总分关系说明

## 交接给
- S09（E2E 联调）
