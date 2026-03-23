# S06 前端实现 - 粘贴截图与确认页框架

## 目录结构

```
frontend/
├── public/
│   └── index.html              # HTML 入口
├── src/
│   ├── types/
│   │   └── index.ts            # 类型定义（单一真理源）
│   ├── services/
│   │   ├── recognitionApi.ts   # S05 识别接口客户端
│   │   └── entitySearchApi.ts  # S02 搜索接口客户端
│   ├── components/
│   │   ├── ScreenshotPasteZone.tsx  # 首屏粘贴组件
│   │   ├── ConfirmationBoard.tsx    # 确认页四区块容器
│   │   ├── ConfidenceBadge.tsx      # 置信度标记组件
│   │   └── EntityPicker.tsx         # 实体搜索/修正选择器
│   ├── pages/
│   │   ├── Paste.tsx          # 首屏页面
│   │   └── Confirm.tsx        # 确认页面
│   ├── App.tsx                # 主应用（页面导航）
│   └── index.tsx              # React 入口
├── package.json               # 依赖和脚本
└── tsconfig.json              # TypeScript 配置
```

## 核心功能实现

### 1. 首屏粘贴截图 (ScreenshotPasteZone)

**功能**
- 支持粘贴剪贴板中的截图
- 支持拖拽文件上传
- 支持点击选择文件
- 自动将图像转换为 Base64 提交给识别接口

**实现文件**
- `src/components/ScreenshotPasteZone.tsx` (210 行)
- `src/pages/Paste.tsx`

**交互流**
```
用户粘贴截图 → Base64 编码 → 调用 /api/v1/recognition/screenshot → 收到 DraftState
```

### 2. 确认页四区块骨架 (ConfirmationBoard)

**四个区块**
1. **候选技能池** (CandidatePool)
   - 显示 50+ 可选技能卡片网格
   - 展示每个技能的图标和名称

2. **已选技能** (PickedAbilities)
   - 按玩家分组（玩家 1-5）
   - 每个玩家 4 个技能槽位
   - 高亮 `needs_review` 项
   - 点击可打开编辑界面

3. **英雄选择** (HeroDisplay)
   - 玩家 1-5 的英雄卡片
   - 显示置信度条
   - 待确认项显示标记

4. **当前轮次** (CurrentRound)
   - 显示当前轮到的玩家
   - 列出所有待确认项目，可快速跳转

**实现文件**
- `src/components/ConfirmationBoard.tsx` (340 行)
- `src/pages/Confirm.tsx`

### 3. 置信度标记 (ConfidenceBadge)

**置信度阈值**（来自 WS2 规范）
- ≥ 0.90: 绿色/安全 ✓
- 0.70-0.90: 黄色/提示 !
- 0.50-0.70: 橙色/建议检查 ⚠
- < 0.50: 红色/强烈修正建议 ✕

**支持两种模式**
- 完整模式：显示百分比、置信度条、修正提示
- 紧凑模式：用于卡片内的内联显示

**实现文件**
- `src/components/ConfidenceBadge.tsx` (120 行)

### 4. 实体搜索/修正 (EntityPicker)

**功能**
- 搜索英雄或技能
- 支持中文、英文、缩写、常用名搜索
- 显示当前选择、识别备选、搜索结果
- 点击选项后自动确认并关闭

**实现文件**
- `src/components/EntityPicker.tsx` (220 行)

## 类型定义 (types/index.ts)

所有数据结构均在 `src/types/index.ts` 定义，包括：

**核心类型**
- `Entity`: 实体定义（英雄/技能）
- `DraftState`: 完整草稿状态（来自 S05）
- `SlotKey`: 槽位标识
- `SlotRecognitionResult`: 单槽位识别结果
- `RecognitionDiagnostics`: 诊断信息

**API 合约**
- `RecognitionRequest/Response`: S05 接口
- `SearchResponse`: S02 接口
- `ConfirmRequest/Response`: S07 接口（待接入）
- `RecommendationRequest/Response`: S08 接口（待接入）

## API 接口集成

### S05: 识别接口 (recognitionApi.ts)

```typescript
async function recognizeScreenshot(
  image_base64: string,
  options?: { match_mode?: string; patch_version?: string }
): Promise<RecognitionResponse>
```

**实现**
- 真实请求：POST `/api/v1/recognition/screenshot`
- 降级方案：提供 `mockRecognition()` 测试函数

### S02: 搜索接口 (entitySearchApi.ts)

```typescript
async function searchEntities(
  query: string,
  type?: 'hero' | 'ability',
  limit?: number
): Promise<SearchResult[]>
```

**实现**
- 真实请求：GET `/api/v1/entities/search?q=...&type=...&limit=...`
- 降级方案：提供 `mockSearch()` 测试函数

## DoD 逐条检查

### ✅ 1. 可粘贴截图并自动触发识别请求
- **实现**：ScreenshotPasteZone 组件，onPaste 事件监听
- **证据**：支持粘贴、拖拽、文件选择三种方式
- **集成点**：recognitionApi.ts 调用 S05 接口

### ✅ 2. 确认页可显示：候选池、已选、英雄、当前轮次
- **实现**：ConfirmationBoard 四区块布局
- **四个区块**：
  - CandidatePool: 网格展示 50+ 技能卡片
  - PickedAbilities: 玩家 1-5 × 4 槽位网格
  - HeroDisplay: 玩家 1-5 英雄卡片 + 置信度条
  - CurrentRound: 轮次信息 + 待修正项列表

### ✅ 3. 展示槽位置信度标记
- **实现**：ConfidenceBadge 组件
- **分级显示**：
  - 绿/黄/橙/红 四档
  - 百分比数字
  - 修正提示
- **位置**：
  - 英雄卡片下方
  - 占位待审查槽位
  - 备选项旁边

## 后续依赖（S07/S08）

### S07 低置信度修正
- 当前已埋入 `EntityPicker` 组件钩子
- 用户点击 `needs_review` 项 → 打开 `EntityPicker` 搜索框
- 选择后自动更新 `confidence_by_slot` 为 0.99

**待接入**
- S07 提供的修正 API (POST `/api/v1/draft/confirm`)
- 将确认按钮连接到后端确认接口

### S08 推荐引擎
- 当前 `onConfirm` 回调已预留接口
- 需要接入 POST `/api/v1/recommendations/next-pick` 获取推荐列表

**待接入**
- 新增 Recommendation.tsx 推荐页面
- 集成推荐卡片显示

## 测试说明

### 本地开发模式
```bash
cd frontend
npm install
npm run dev
```

### 模式切换
- 默认使用 `mockRecognition()` 和 `mockSearch()` 测试数据
- 若配置 `REACT_APP_API_BASE=http://localhost:8000/api/v1`，则自动切换真实接口

### 模拟识别结果
- `mockRecognition()` 返回 5 个玩家的完整 DraftState
- 包含已选技能、英雄、置信度、needs_review 标记
- 可用于 UI 界面调试

## 文件清单

新增 12 个文件（总计约 1500 行代码）：

```
frontend/public/index.html                          (20 行)
frontend/src/types/index.ts                         (280 行) ✓ 类型定义
frontend/src/services/recognitionApi.ts            (90 行)  ✓ S05 接口
frontend/src/services/entitySearchApi.ts           (70 行)  ✓ S02 接口
frontend/src/components/ScreenshotPasteZone.tsx    (210 行) ✓ 首屏粘贴
frontend/src/components/ConfidenceBadge.tsx        (120 行) ✓ 置信度标记
frontend/src/components/EntityPicker.tsx           (220 行) ✓ 搜索修正
frontend/src/components/ConfirmationBoard.tsx      (340 行) ✓ 四区块骨架
frontend/src/pages/Paste.tsx                       (20 行)
frontend/src/pages/Confirm.tsx                     (50 行)
frontend/src/App.tsx                               (60 行)  ✓ 页面导航
frontend/src/index.tsx                             (15 行)
frontend/package.json                              (20 行)
frontend/tsconfig.json                             (20 行)
```

## 关键设计

### 1. 单一真理源
- 所有类型定义集中在 `src/types/index.ts`
- 与 S01-S05 的后端契约严格对应

### 2. 分层架构
- **页面层** (pages/): PastePage, ConfirmPage
- **组件层** (components/): 高度可复用的原子组件
- **服务层** (services/): API 客户端 + Mock 降级

### 3. 置信度驱动的 UI
- `needs_review` 槽位高亮
- 自动聚焦待修正项
- 置信度阈值触发 UI 样式变化

### 4. 容错设计
- 图像读取失败有提示
- API 调用失败降级到 Mock 数据
- 识别失败有错误页面

---

**完成时间**：2026-03-19 20:42  
**实现者**：session-3  
**验收人**：总管（待审核）
