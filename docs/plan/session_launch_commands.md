# 并行 Session 启动命令（可直接复制）

> 用法：分别复制下面 3 段，粘贴到 3 个新 session 里执行。  
> 本轮并行目标：`S01`、`S03`、`S06`。

---

## Session-1 启动命令（S01 数据标准化）

```text
你现在负责 S01（OpenDota 数据拉取与标准化），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S01_data_normalization.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S01 的 owner 改成 session-1，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务
- 基于 OpenDota 构建 hero/ability 标准化实体数据
- 保证字段：entity_id/entity_type/canonical_name_en/canonical_name_zh/aliases/search_tokens/patch_version
- 做去重与字段完整性校验
- 准备至少 20 个中文常见名/别名示例

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，必须附 evidence（json 样例 + 校验结果）
- 不允许私改接口契约；如需改动，先在 C.变更请求区登记 CR
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 还有哪些风险/待办
```

---

## Session-2 启动命令（S03 锚点定位与 ROI 切片）

```text
你现在负责 S03（锚点定位与 ROI 切片），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S03_anchor_and_roi.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S03 的 owner 改成 session-2，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务
- 实现分辨率无关（1080p/1440p/4k）的锚点定位策略
- 输出关键区域 bbox（至少：候选技能区、玩家已选区）
- 输出槽位切片列表（slot_key -> bbox / roi）
- 定位失败场景必须返回结构化诊断信息

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（不同分辨率样例、slot_key输出）
- 若发现契约不够用，先在 C.变更请求区登记 CR
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 识别失败时的错误码/诊断格式
```

---

## Session-3 启动命令（S06 前端粘贴+确认页骨架）

```text
你现在负责 S06（前端粘贴截图与确认页框架），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S06_frontend_paste_confirm_shell.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S06 的 owner 改成 session-3，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务
- 做首屏 ScreenshotPasteZone（支持粘贴截图并触发识别请求）
- 做确认页四区块骨架（候选池/已选技能/英雄/当前轮次）
- 展示置信度标记（先占位即可，后续给 S07 接修正交互）

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（页面截图或录屏 + 请求日志）
- 不私改契约；若需改动先在 C.变更请求区登记 CR
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 当前还缺哪些后续依赖（如 S05/S07）
```

---

## Session-4 启动命令（S04 图标匹配与置信度计算）

```text
你现在负责 S04（图标匹配与置信度计算），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S04_icon_match_confidence.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S04 的 owner 改成 session-4，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务（依赖 S01 数据与 S03 切片规则）
- 接收 S03 输出的槽位切片列表
- 使用 S01 标准化实体库（优先利用 opendota_id / entity_id 映射图标）
- 实现两阶段匹配：粗召回（如 pHash/直方图） + 精排（如模板相似度/ORB）
- 为每个 slot_key 输出：entity_id（或 unknown）、confidence（0-1.0）
- 对 Top1/Top2 置信度差距过小的槽位，标记入 `needs_review_slots`

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（槽位识别样例，必须含高/低置信度与 unknown 场景测试）
- 代码须包含单元测试
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 低置信度（needs_review）的判定阈值说明
```

---

## Session-5 启动命令（S05 识别接口与 DraftState 组装）

```text
你现在负责 S05（识别接口与 DraftState 组装），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S05_recognition_api_draftstate.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S05 的 owner 改成 session-5，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务（依赖 S04 识别结果，服务于 S06 前端契约）
- 实现对外 API：POST /api/v1/recognition/screenshot
- 接收 `image_base64`，串联 S03 与 S04 的处理逻辑
- 组装并返回标准 DraftState（参考 docs/plan/execution_ws3_backend_recommendation.md 与 S06 已冻结的 frontend/src/types/index.ts 契约）
- 返回字段必须包含：available_abilities, picked_by_player, hero_by_player, current_turn_player, confidence_by_slot, needs_review_slots
- 英雄识别可返回 unknown，不应阻塞主流程

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（成功和失败请求的真实响应样例）
- 提供可本地调用的 curl/python 请求脚本样例
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 契约是否与 S06 完全对齐（特别是 image_base64 字段与 1-10 玩家槽位支持）
```

---

## Session-2 启动命令（S02 实体检索与别名匹配服务）

```text
你现在负责 S02（实体检索与别名匹配服务），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S02_entity_search_service.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S02 的 owner 改成 session-2（或当前），status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务（依赖 S01 数据，为前端修正组件提供搜索）
- 接收 S01 输出的标准化实体数据（`data/processed/standardized_entities.json`）
- 提供后端搜索接口：`GET /api/v1/entities/search?q={query}&type={hero|ability|all}&limit=10`
- 支持英文全名、中文名、缩写、俗称的检索
- 实现排序策略：精确 > 前缀 > 模糊，结果按策略打分返回
- 完善 FastAPI 的路由配置并实现响应结构（参考契约 `frontend/src/types/index.ts` 中的 `SearchResponse`）

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（必须包含至少 20 条针对拼音首字母/别名/中文名的请求返回样例）
- 代码必须包含针对排序与过滤策略的单元测试
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 对前缀和模糊匹配的具体算法/权重策略说明
```

---

## Session-7 启动命令（S07 低置信度修正与搜索选择器）

```text
你现在负责 S07（前端低置信度修正交互与状态提交），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S07_frontend_review_and_override.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S07 的 owner 改成 session-7，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务（建立在 S06 基础上，打通修正与确认闭环）
- 将 `frontend/src/components/EntityPicker.tsx` 的 Mock 搜索替换为真实 S02 接口 (`GET /api/v1/entities/search`)
- 实现前端修正交互的完善：`needs_review` 项可点选搜索修正，并正确写回 `DraftState` 的 `entity_id` 且更新置信度清除异常标记
- 实现 `POST /api/v1/draft/confirm` 前端请求逻辑（以及后端的占位/透传接口，如果尚未就绪）
- 实现确认成功后的视图流转逻辑（准备切换到 S08 的推荐页，或展示成功消息）

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（修正前后 payload 对比，完整确认请求响应日志，包含截图或详细描述）
- 保持前端可本地构建通过 (`npm run build`)
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 当用户搜索结果为空或接口失败时的降级/提示处理策略
```

---

## Session-8 启动命令（S08 推荐引擎 v1 与细节解释）

```text
你现在负责 S08（推荐引擎 v1 与 5维偏好打分），请严格按以下要求执行：

1) 必读文件
- docs/plan/session_master_board.md
- docs/plan/session_acceptance_standards.md
- docs/plan/session_communication_protocol.md
- docs/plan/sessions/S08_recommendation_engine_v1.md
- docs/plan/session_checkin_log.md

2) 开工前先在 docs/plan/session_checkin_log.md 做两件事
- 在 A.当前状态总览里把 S08 的 owner 改成 session-8，status 改成 in_progress，last_update 填当前时间
- 在 B.Check-in 记录区新增一条 in_progress 记录（按模板）

3) 实施任务（提供核心的业务价值：选技推荐）
- 基于 S01 数据构建本地推荐算法（或使用你预先定义的粗算模拟分数模型）
- 实现 API：`POST /api/v1/recommendations/next-pick`
- 输入：完整的 `DraftState`（含我方/敌方已选）+ 5维偏好（爆发、控制、生存、机动、发育）
- 输出：Top N 候选技能，必须提供详细结构的解释（总分、`score_breakdown` 分项得分、`evidence` 数据源依据、`risks` 风险、`fallback` 备选）
- 确保输入存在 `unknown` 槽位时算法能够安全降级，不抛出异常

4) 交付要求
- 完成后在 B.Check-in 记录区写 review 记录，附 evidence（基于某固定 DraftState 和不同 5 维偏好参数时的 TopN 排序响应样例对比）
- 解释输出要求文字详细、多维度展示分值占比
- 不要标记 done，等总管验收

5) 输出给我
- 你改了哪些文件
- DoD 是否逐条满足
- 详细打分项（协同分、基础强度分、偏好匹配分）之间的权重组合计算方式
```

---

## 总管提示（给你）


- 等三个 session 都提交 `review` 后，你再统一做验收。
- 验收结论写入：`docs/plan/session_checkin_log.md` 的 D 区。
