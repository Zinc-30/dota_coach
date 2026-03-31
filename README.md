# DOTA Coach - Ability Draft 助手

DOTA2 Ability Draft 模式的本地助手工具。粘贴游戏截图，自动识别当前局面（英雄、技能、选择状态），辅助推荐最优技能选择。

## 特性

- **截图识别**: 粘贴游戏截图，OpenCV 自动定位并识别英雄/技能
- **智能搜索**: 支持中文、英文、缩写、拼音、俗称等多种查询方式（3092 个实体）
- **推荐引擎**: 4 层加权评分（基础强度 25% + 协同 35% + 反制 15% + 偏好 25%）
- **低置信度修正**: 识别不确定的项目高亮提示，用户可手动搜索替换
- **纯本地运行**: 不依赖任何云服务或 AI API，零 token 消耗

## 技术架构

```
┌─────────────────────────────────────────┐
│  React/TypeScript 前端 (port 3000)       │
│  粘贴截图 → 确认/修正 → 查看推荐         │
└──────────────┬──────────────────────────┘
               │ HTTP
┌──────────────▼──────────────────────────┐
│  FastAPI 后端 (port 8000)                │
│                                          │
│  POST /api/v1/recognition/screenshot     │
│  GET  /api/v1/entities/search            │
│  POST /api/v1/recommendations/next-pick  │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│  本地数据 & OpenCV                       │
│  standardized_entities.json (3092 实体)  │
│  ORB 特征匹配 + 模板匹配                 │
└─────────────────────────────────────────┘
```

## 快速开始

### 环境要求

- Python >= 3.10
- Node.js >= 18
- [uv](https://docs.astral.sh/uv/) (推荐) 或 pip

### 安装 (uv)

```bash
# 安装 uv (如未安装)
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# 克隆项目
git clone <repo-url> dota-coach
cd dota-coach

# 安装 Python 依赖（uv 会自动创建虚拟环境）
uv sync

# 安装开发依赖（含测试工具）
uv sync --extra dev

# 安装前端依赖
cd frontend && npm install && cd ..
```

### 安装 (pip)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

### 启动

```bash
# 终端 1: 启动后端
uv run python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000

# 终端 2: 启动前端（正常启动）
cd frontend
npm run dev

# 如果提示 3000 端口被占用，改用以下命令（自动杀旧进程再启动）
npm run dev:fresh
```

浏览器访问 `http://localhost:3000`。

> **提示：** 若要彻底避免端口残留，可在关闭 Cursor 前手动执行 `cd frontend && npx kill-port 3000`；或直接关闭终端面板中的前端进程（Ctrl+C）。

### 运行测试

```bash
# E2E 集成测试 (需先启动后端)
uv run python backend/test_s09_e2e.py

# S02 搜索服务单元测试
uv run python -m unittest backend.test_s02 -v
```

## API 接口

### POST /api/v1/recognition/screenshot

截图识别，返回 DraftState。

```json
// 请求
{ "image_base64": "<base64-encoded-png>", "match_mode": "ability_draft" }

// 响应
{
  "success": true,
  "draft_state": {
    "available_abilities": ["ability_blink", ...],
    "picked_by_player": { "slot_1": "ability_x", ... },
    "confidence_by_slot": { "slot_1": 0.92, ... },
    "needs_review_slots": ["slot_3"]
  }
}
```

### GET /api/v1/entities/search

实体搜索，支持英文/中文/缩写/俗称。

```
GET /api/v1/entities/search?q=AM&type=hero&limit=5
```

### POST /api/v1/recommendations/next-pick

推荐下一个技能选择。

```json
// 请求
{
  "draft_state": { ... },
  "preferences": { "aggressive": 0.8, "defensive": 0.2, "utility": 0.0, "synergy": 0.6, "counter": 0.2 },
  "top_n": 5
}

// 响应
{
  "success": true,
  "recommendations": [
    {
      "entity_id": "ability_mana_shield",
      "total_score": 76.45,
      "scores": { "base_strength": 68.0, "synergy_score": 78.5, "anti_enemy": 22.0, "preference_match": 64.2 },
      "reasoning": "...",
      "evidence": ["Base: 68/100", "Synergy: 78.5/100", ...]
    }
  ]
}
```

## 项目结构

```
dota-coach/
├── backend/                  # FastAPI 后端
│   ├── app.py                # 应用入口
│   └── api/v1/
│       ├── recognition.py    # 截图识别 API
│       ├── entities.py       # 实体搜索 API
│       └── recommendations.py # 推荐引擎 API
├── frontend/                 # React 前端
│   └── src/
│       ├── pages/            # 粘贴页 / 确认页
│       ├── components/       # 确认面板 / 实体选择器
│       └── services/         # API 调用层
├── src/data_pipeline/        # 数据处理管线
│   ├── roi_locator.py        # ROI 区域定位
│   ├── icon_matcher.py       # 图标匹配
│   └── entity_standardizer.py # 实体标准化
├── data/
│   ├── raw/                  # OpenDota 原始数据
│   └── processed/            # 标准化后数据 (3092 实体)
├── pyproject.toml            # Python 依赖 (uv)
└── requirements.txt          # Python 依赖 (pip 兼容)
```

## AI Token 消耗分析

**本项目运行时不消耗任何 AI token。**

| 功能模块 | 实现方式 | AI 依赖 |
|----------|---------|---------|
| 截图识别 | OpenCV ORB 特征匹配 + 模板匹配 | 无 |
| 实体搜索 | 本地字符串匹配（精确/前缀/模糊） | 无 |
| 推荐引擎 | 规则算法（4 层加权公式） | 无 |
| 数据来源 | OpenDota 公开 API（仅初始化时拉取一次） | 无 |

所有计算均在本地完成，不调用 OpenAI / Anthropic / 任何 LLM 服务。运行成本为零。

## Windows 平台支持

本项目可以在 Windows 上运行。所有依赖均提供 Windows 预编译包。

### Windows 安装

```powershell
# 安装 uv
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# 安装依赖
uv sync

# 启动后端
uv run python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000

# 启动前端 (另开终端)
cd frontend
npm install
npm run dev          # 正常启动
# 端口被占时改用:
npm run dev:fresh    # 自动杀掉 3000 端口旧进程再启动
```

### Windows 注意事项

| 项目 | 状态 | 说明 |
|------|------|------|
| Python 依赖 | 全部兼容 | fastapi / uvicorn / pydantic / opencv-python / numpy / Pillow 均有 Windows wheel |
| 路径处理 | 兼容 | 代码使用 `pathlib.Path`，自动适配路径分隔符 |
| OpenCV | 兼容 | `opencv-python` 通过 pip/uv 安装即可，无需额外编译 |
| Node.js 前端 | 兼容 | React + TypeScript 跨平台 |
| VC++ 运行时 | 可能需要 | `opencv-python` 依赖 VC++ Redistributable，Windows 10+ 一般已预装 |

## License

MIT
