# Ability Draft 助手执行方案总览（截图优先）

## 0. 已锁定决策

- 运行形态：纯本地
- 启动方式：用户手工截图后粘贴
- 推荐偏好：5 维（爆发 / 控制 / 生存 / 机动 / 发育）
- 数据源优先级：先 OpenDota
- 推荐解释：细节优先（显示分项得分与证据）
- 英雄信息：可缺省，不阻塞推荐

---

## 1. 文档拆分

1. `docs/plan/execution_ws1_data_foundation.md`
   - 统一词库、ID 映射、DraftState 模型
2. `docs/plan/execution_ws2_local_recognition.md`
   - 本地图像识别链路（截图 -> 结构化状态）
3. `docs/plan/execution_ws3_backend_recommendation.md`
   - OpenDota 数据管线、推荐引擎、接口服务
4. `docs/plan/execution_ws4_frontend_confirmation.md`
   - 首屏粘贴、确认页、修正交互、推荐页
5. `docs/plan/execution_ws5_eval_ops.md`
   - 质量评估、回归样本、迭代机制
6. `docs/plan/execution_parallel_workstreams.md`
   - 并行拆分、依赖与同步点

---

## 2. 实施阶段（里程碑）

### M0：基础可运行
- 建好实体词库与 DraftState
- 前端可粘贴截图并展示识别结果（即使有 unknown）

### M1：确认页闭环
- 完成低置信度高亮与人工修正
- 完成确认提交与标准化

### M2：推荐闭环
- 完成 5 维偏好输入
- 输出 TopN + 分项得分 + 证据

### M3：质量增强
- 建识别/推荐评估集
- 回归检测与样本沉淀

---

## 3. 最小验收标准

- 用户只做 3 件事：粘贴截图、修正少量项、点击推荐
- 系统可输出可解释 TopN 推荐
- 任何英雄识别失败不应阻塞主流程
- 所有输出状态统一为内部 ID（不使用裸文本）

---

## 4. Session 管理文档（新）

- `docs/plan/session_master_board.md`
  - 每个 session 的独立任务分配与依赖
- `docs/plan/sessions/S01_data_normalization.md` ~ `S09_e2e_integration_and_baseline.md`
  - 单 session 任务说明（可独立认领）
- `docs/plan/session_acceptance_standards.md`
  - 总管验收标准与驳回规则
- `docs/plan/session_communication_protocol.md`
  - 沟通节奏、阻塞升级、契约变更规则
- `docs/plan/session_checkin_log.md`
  - 全员唯一 check-in 文件（进度 + 证据 + 验收结论）
