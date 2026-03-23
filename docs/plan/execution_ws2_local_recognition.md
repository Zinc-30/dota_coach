# WS2：本地图像识别（截图 -> DraftState）

## 1. 目标

- 输入：用户粘贴的全屏截图
- 输出：结构化 DraftState + 每槽位置信度
- 要求：分辨率不固定时仍可运行

---

## 2. 识别管线

## P1. 锚点定位（Resolution-Agnostic）
- 基于 UI 稳定元素定位关键区块
- 计算缩放与偏移
- 输出：关键区域 bbox（技能池、玩家栏、回合区）

## P2. ROI 切片
- 按相对坐标裁剪技能格/头像格/已选格
- 输出：槽位图像列表（带 slot_key）

## P3. 图标匹配
- 粗召回：pHash / 直方图 Top-K
- 精排：模板相似度 / ORB 特征
- 输出：`slot_key -> entity_id + confidence`

## P4. 置信度与异常
- Top1/Top2 差距小 -> `needs_review`
- 槽位空白或遮挡 -> `unknown`

## P5. 结构化组装
- 组装为 DraftState
- 标记 `needs_review_slots`

---

## 3. 确认页联动要求

- 每个槽位必须返回 `slot_key`
- 每个槽位必须返回 `confidence`
- 必须返回 `diagnostics`（锚点置信度、警告信息）

---

## 4. 验收标准

- 常见分辨率（1080p/1440p/4k）可完成锚点定位
- 识别失败不会阻塞流程，必须可落到人工修正
- 输出 DraftState 字段完整（允许 unknown）

---

## 5. 风险与对策

- 风险：UI 主题或亮度影响匹配
  - 对策：预处理标准化（亮度、对比度、边缘增强）
- 风险：局部遮挡
  - 对策：槽位级 unknown + 确认页修正
