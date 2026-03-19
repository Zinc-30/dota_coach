# DOTA2 Ability Draft 优化系统 — 数据需求与获取途径

## 1. 数据分类总览

```
所需数据
├── 实时数据（每局 Draft 中动态变化）
│   ├── 当前技能池（哪些技能可选）
│   ├── 已选技能状态（谁选了什么）
│   └── 当前轮到谁选
├── 静态数据（离线一次性构建）
│   ├── 技能描述 / 数值
│   ├── 技能类型标签
│   └── 英雄模型信息
└── 历史统计数据（离线训练 / 定期更新）
    ├── 技能组合胜率
    ├── 单技能强度
    └── 技能 Synergy 矩阵
```

---

## 2. 实时数据（Draft 状态感知）

### 2.1 当前技能池 & 已选状态

这是最难获取的部分，几种方案对比：

| 方案 | 原理 | 可行性 | 难度 |
|------|------|--------|------|
| **截图 + OCR/Vision** | 截取游戏画面，用 LLM Vision 或 OCR 识别技能名 | ✅ 可行 | 中 |
| **GSI（Game State Integration）** | DOTA2 官方支持，通过 HTTP 回调推送游戏状态 | ⚠️ **AD 模式支持有限**，主要推送比赛数据 | 低~中 |
| **OpenDota / Stratz 实时 API** | 需要比赛 match_id，Draft 阶段无法实时获取 | ❌ 不适用于实时 | - |
| **Windrun.io / 第三方覆盖层** | 部分工具有 AD 支持 | ⚠️ 功能有限 | - |

**结论：目前最可行的实时感知方案是截图 + Vision**

```
实现流程：
游戏画面截图
    ↓
LLM Vision（GPT-4V / Gemini）识别技能格子
    ↓
输出：{slot_1: "Mirana Arrow", slot_2: "...", ...}
    ↓
匹配技能数据库
    ↓
Draft Solver 给出推荐
```

**截图识别的关键点：**
- DOTA2 支持 `-console` 启动参数，可配合截图工具自动截图
- 技能图标辨识率高（图标固定），比文字 OCR 更稳定
- 可以用图标哈希匹配，离线建立图标→技能名映射表
- 也可以直接调 GPT-4V 描述画面，提示词引导识别格子状态

---

### 2.2 轮次/位置信息

- 玩家位置（1~10号位）：截图识别，或用户手动输入
- 当前轮次：蛇形顺序固定（1→10→10→1 循环），可本地计算

---

## 3. 静态数据（技能/英雄信息库）

### 3.1 技能描述 & 数值

| 数据源 | 内容 | 获取方式 |
|--------|------|----------|
| **DOTA2 官方 Wiki** | 技能描述、伤害值、CD、消耗、行为类型 | 爬虫（wiki.dotabuff.com / dota2.fandom.com）|
| **DOTA2 VPKs（游戏文件）** | 原始数值（最准确） | 解包 `npc_abilities.txt`，工具：[ValveResourceFormat](https://github.com/SteamDatabase/ValveResourceFormat) |
| **OpenDota Abilities API** | `GET /constants/abilities` | ✅ 直接调用，有描述和属性 |
| **Stratz GraphQL API** | 技能描述、属性、版本变更历史 | ✅ GraphQL 查询，有免费 tier |

**OpenDota 一键获取所有技能：**
```bash
curl https://api.opendota.com/api/constants/abilities > abilities.json
# 返回约 500+ 条技能，含 dname, desc, attrib, behavior 等字段
```

**技能关键字段：**
```json
{
  "mirana_arrow": {
    "dname": "Sacred Arrow",
    "desc": "Launches a sacred arrow...",
    "attrib": [
      {"key": "stun_duration_tooltip", "value": "0.5 / 1.0 / 1.5 / 2.0 / 5.0"}
    ],
    "behavior": ["no_target", "point"],
    "dmg_type": "magical",
    "bkbpierce": "no"
  }
}
```

### 3.2 英雄模型信息

| 数据源 | 内容 | 获取方式 |
|--------|------|----------|
| OpenDota `/constants/heroes` | 属性（力量/敏捷/智力）、定位、移速、攻击类型 | REST API |
| Stratz | 英雄胜率、定位标签 | GraphQL |

---

## 4. 历史统计数据

### 4.1 技能组合胜率（最核心）

| 数据源 | 说明 | 获取方式 |
|--------|------|----------|
| **OpenDota `/explorer`** | SQL 查询引擎，可查 Ability Draft 历史对局 | GraphQL / SQL |
| **Stratz AD 统计** | 有专门的 Ability Draft 技能胜率统计页 | GraphQL API |
| **Dotabuff AD 页面** | 有展示，但无公开 API（需爬虫）| 爬虫 |

**OpenDota 查询示例（获取 AD 对局数据）：**
```sql
-- 通过 Explorer API 查询 Ability Draft 对局
SELECT ability_upgrades_arr, radiant_win
FROM public_matches
WHERE game_mode = 18  -- 18 = Ability Draft
  AND start_time > UNIX_TIMESTAMP(NOW() - INTERVAL 3 MONTH)
LIMIT 10000
```

**Stratz GraphQL 查询技能胜率：**
```graphql
{
  constants {
    abilities {
      id
      name
      stats {
        winCount
        matchCount
      }
    }
  }
}
```

### 4.2 单技能强度（直接可用）

Stratz 和 Dotabuff 都有 Ability Draft 模式下的**单技能胜率排行**，可直接作为强度基准：

- Stratz: https://stratz.com/abilities （可按模式筛选）
- Dotabuff: https://www.dotabuff.com/heroes/abilities

### 4.3 LLM 评估补充（无历史数据时）

```python
ABILITY_EVAL_PROMPT = """
你是一个 DOTA2 专家。请评估以下技能在 Ability Draft 模式中的强度。

技能名：{ability_name}
技能描述：{ability_desc}
技能属性：{ability_attrib}

请输出：
1. 强度评分（0-10）
2. 技能类型标签（从以下选择：Nuke/Disable/AoE/Sustain/Escape/Initiation/Buff/Debuff）
3. 最佳搭配技能类型（1-2个）
4. 简要理由（2句话）

输出 JSON 格式。
"""
```

---

## 5. 数据获取优先级 & 建议路线

### 第一阶段（MVP，1-2天可跑通）

```
1. 调 OpenDota /constants/abilities → 建技能信息库
2. 调 Stratz GraphQL → 获取单技能胜率排行
3. 用 LLM 给技能打 Synergy 标签（不需要历史数据）
4. 用户手动输入当前 Draft 状态（文字输入）→ 输出推荐
```

### 第二阶段（准确率提升）

```
5. 爬取 OpenDota Explorer AD 对局数据 → 训练 combo 胜率模型
6. 加入截图识别（Vision API）→ 自动感知 Draft 状态
```

### 第三阶段（实时集成）

```
7. 开发 DOTA2 覆盖层（Overlay）→ 实时推荐显示在游戏内
8. 尝试 GSI 集成（如果 AD 模式支持的话）
```

---

## 6. 汇总：数据 × 途径矩阵

| 数据类型 | 最佳途径 | 备选 | 实时性 |
|----------|----------|------|--------|
| 技能描述/数值 | OpenDota `/constants/abilities` | VPK 解包 | 离线 |
| 英雄信息 | OpenDota `/constants/heroes` | Stratz | 离线 |
| 单技能胜率 | Stratz GraphQL | Dotabuff 爬虫 | 每日更新 |
| Combo 胜率 | OpenDota Explorer SQL | Stratz | 每周更新 |
| 技能 Synergy | LLM 评估 + 数据验证 | 人工标注 | 离线 |
| 当前 Draft 状态 | 截图 + Vision API | 手动输入 | **实时** |
| 版本变更 | Stratz / 官方 Patch Notes | | 每版本 |

---

## 7. 关键 API 参考

```
OpenDota（免费，无需 key）：
  https://api.opendota.com/api/constants/abilities
  https://api.opendota.com/api/constants/heroes
  https://api.opendota.com/api/explorer?sql=...

Stratz（免费 tier，需注册 token）：
  https://api.stratz.com/graphql
  文档：https://docs.stratz.com

DOTA2 VPK 解包工具：
  https://github.com/SteamDatabase/ValveResourceFormat
  目标文件：game/dota/pak01_dir.vpk → scripts/npc/npc_abilities.txt
```
