# S05：识别接口与 DraftState 组装

## 目标
把识别链路对外收敛为单一接口，并返回标准 DraftState。

## 输入
- S04 槽位识别结果

## 输出
- `POST /api/v1/recognition/screenshot`
- 响应包含：`draft_state`, `diagnostics`, `recognition_id`

## 约束
- 输出字段与已冻结契约一致
- 英雄可 `unknown`，不阻塞

## DoD（完成定义）
1. 接口可接收截图并返回 DraftState。
2. 字段完整：
   - `available_abilities`
   - `picked_by_player`
   - `hero_by_player`
   - `current_turn_player`
   - `confidence_by_slot`
   - `needs_review_slots`
3. 错误场景有结构化错误响应。

## 验收证据
- 成功请求/响应样例
- 失败请求/响应样例

## 交接给
- S06（确认页展示）
- S07（修正交互）
- S09（E2E 联调）
