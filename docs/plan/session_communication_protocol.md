# Session 沟通与协作协议（总管制）

## 1. 角色定义

- **总管（你指定我）**：
  - 维护任务分配、依赖关系、验收标准
  - 审核 check-in，决定 `review/done/rejected`
- **执行 session**：
  - 按 `Sxx` 文档交付
  - 遇阻塞立即上报，不私自改契约

---

## 2. 唯一沟通载体

- 统一使用：`docs/plan/session_checkin_log.md`
- 禁止分散在多个文件各自汇报进度

---

## 3. 沟通节奏

1. **认领时**：写一条 `in_progress` check-in
2. **完成开发时**：写一条 `review` check-in（附证据）
3. **被驳回时**：写一条 `in_progress`（说明修复计划）
4. **通过验收时**：总管写 `done`

---

## 4. 升级路径（Blocker）

当遇到以下情况必须标记 `blocked`：
- 依赖任务未交付
- 契约字段不一致
- 本地环境不可复现

`blocked` 记录必须包含：
- 阻塞来源（依赖哪个 Sxx）
- 期望输入（缺什么）
- 临时绕行方案（如果有）

---

## 5. 契约变更规则

- 任何接口字段变更都要先在 check-in 写 `change_request`
- 总管批准后才能修改
- 未批准变更直接判定 `rejected`

---

## 6. 标准 check-in 模板

```md
## [YYYY-MM-DD HH:mm] Sxx - <status>
- owner: <session name>
- summary: <完成了什么>
- files: <改动文件列表>
- evidence: <日志/截图/请求响应>
- blockers: <无则写 none>
- next: <下一步>
```
