# Session Master Board（总控任务分配）

> 目标：把 MVP 拆成“每个 session 可单独执行”的任务单元。  
> 管理方式：每个 session 只认领一个 `Sxx` 任务，完成后统一写入 `docs/plan/session_checkin_log.md`。

---

## 1. 任务分配总表

| Session ID | 任务主题 | 并行性 | 依赖 | 交付物 | 验收人 |
|---|---|---|---|---|---|
| S01 | OpenDota 数据拉取与标准化 | 可并行 | 无 | 标准化 hero/ability 数据文件 | 总管 |
| S02 | 实体检索与别名匹配服务 | 可并行 | S01 | `/entities/search` 可用 | 总管 |
| S03 | 识别锚点定位与 ROI 切片 | 可并行 | 无 | 区域定位与槽位切片模块 | 总管 |
| S04 | 图标匹配与置信度计算 | 可并行 | S03, S01 | 槽位识别与 `confidence` 输出 | 总管 |
| S05 | 识别接口与 DraftState 组装 | 可并行 | S04 | `/recognition/screenshot` 接口 | 总管 |
| S06 | 前端粘贴截图与确认页框架 | 可并行 | 无 | 首屏粘贴 + 确认页骨架 | 总管 |
| S07 | 低置信度修正与搜索选择器 | 可并行 | S02, S06, S05 | 可编辑 `needs_review` 项 | 总管 |
| S08 | 推荐引擎 v1 与细节解释 | 可并行 | S01 | `/recommendations/next-pick` 接口 | 总管 |
| S09 | E2E 联调与回归样本基线 | 串行收敛 | S05, S07, S08 | 端到端可跑与基线报告 | 总管 |

---

## 2. 分配规则

1. 一次只认领一个 `Sxx`。
2. 认领即在 check-in 文件写 `status: in_progress`。
3. 所有交付必须带“证据”：接口示例、截图或日志。
4. 未满足 DoD（Definition of Done）不得标记 done。
5. 被依赖任务未通过验收前，下游只可做桩接入，不可宣称完成。

---

## 3. 并行建议（第一轮）

- 可同时启动：`S01`、`S03`、`S06`
- 第二批并行：`S02`、`S04`、`S08`
- 第三批收敛：`S05`、`S07`
- 最终收口：`S09`

---

## 4. 统一状态枚举

- `planned`
- `in_progress`
- `blocked`
- `review`
- `done`
- `rejected`
