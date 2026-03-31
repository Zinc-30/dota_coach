"""
从 d2vpkr (Dota2 官方本地化文件的公开镜像) 解析中文技能名/描述，
与现有 standardized_entities.json 合并，输出增强版 JSON。

数据来源：
  - abilities_schinese.txt  → 技能中文名、描述、Lore、神杖/魔晶说明、英雄中文名 (npc_dota_hero_xxx:n)
  - dota_schinese.txt       → 备用英雄数据

不修改任何原始文件，只读取 + 生成新文件。
"""

import json
import os
import re
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "data", "processed")

ABILITIES_ZH_PATH = "/tmp/abilities_schinese.txt"
DOTA_ZH_PATH = "/tmp/dota_schinese.txt"
ENTITIES_PATH = os.path.join(OUT_DIR, "standardized_entities.json")


def parse_valve_kv(filepath):
    """
    解析 Valve KeyValue 格式文件（简化版，只提取 "key" "value" 对）。
    
    该函数用于解析官方 Dota2 本地化文件。格式示例：
        "DOTA_Tooltip_ability_xxx"    "技能名称"
        "npc_dota_hero_abc:n"         "英雄名称"
    
    Args:
        filepath: KV 文件路径（如 abilities_schinese.txt）
    
    Returns:
        dict: key → value 键值对字典
    """
    result = {}
    with open(filepath, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            # 跳过注释和空行
            if not line or line.startswith("//") or line in ("{", "}"):
                continue
            # 匹配 "key" "value" 格式（支持制表符和空格分隔）
            m = re.match(r'"([^"]+)"\s+"([^"]*)"', line)
            if m:
                result[m.group(1)] = m.group(2)
    return result


def clean_html(text):
    """
    去除 Valve 文本中的 HTML 标签和占位符。
    
    官方本地化文件中的描述常含有：
    - HTML 标签: <br>, <span class="Footnote">, 等
    - 变量占位符: %dMODIFIER_PROPERTY_PHYSICAL_ARMOR_BONUS%, 等
    
    Args:
        text: 包含 HTML/占位符的原始文本
    
    Returns:
        str: 清理后的纯文本
    """
    if not text:
        return text
    # 移除所有 HTML 标签
    text = re.sub(r"<[^>]+>", "", text)
    # 用 "X" 占位符替换变量占位符
    text = re.sub(r"%[a-zA-Z_]+%", "X", text)
    return text.strip()


def build_ability_localization(kv_dict):
    """
    从 KV 字典构建技能本地化数据。
    
    逻辑：
    1. 先匹配特定后缀键 (Description/Lore/scepter/shard)
    2. 最后匹配纯名称键，避免贪婪匹配
    3. 使用 [a-z0-9_]+ 而非 [a-z_0-9]+ 来避免匹配后缀中的大写字母
    
    Args:
        kv_dict: 从 abilities_schinese.txt 解析得到的 KV 字典
    
    Returns:
        dict: ability_key → {name_zh, desc_zh, lore_zh, scepter_zh, shard_zh}
    """
    ability_zh = {}
    ABILITY_PREFIX = r"DOTA_Tooltip_[Aa]bility_"
    ABILITY_KEY = r"([a-z0-9_]+)"  # 只匹配小写+数字+下划线，避免贪婪匹配大写字母

    for k, v in kv_dict.items():
        # 描述: DOTA_Tooltip_ability_xxx_Description
        m = re.match(ABILITY_PREFIX + ABILITY_KEY + r"_Description$", k)
        if m:
            key = m.group(1)
            ability_zh.setdefault(key, {})["desc_zh"] = clean_html(v)
            continue

        # Lore
        m = re.match(ABILITY_PREFIX + ABILITY_KEY + r"_Lore$", k)
        if m:
            key = m.group(1)
            ability_zh.setdefault(key, {})["lore_zh"] = v
            continue

        # 神杖
        m = re.match(ABILITY_PREFIX + ABILITY_KEY + r"_scepter_description$", k, re.IGNORECASE)
        if m:
            key = m.group(1)
            ability_zh.setdefault(key, {})["scepter_zh"] = clean_html(v)
            continue

        # 魔晶
        m = re.match(ABILITY_PREFIX + ABILITY_KEY + r"_shard_description$", k, re.IGNORECASE)
        if m:
            key = m.group(1)
            ability_zh.setdefault(key, {})["shard_zh"] = clean_html(v)
            continue

        # 技能名: DOTA_Tooltip_ability_xxx (不含任何已知后缀)
        # 放最后匹配，确保不会吞掉 _Description 等后缀
        m = re.match(ABILITY_PREFIX + ABILITY_KEY + r"$", k)
        if m:
            key = m.group(1)
            ability_zh.setdefault(key, {})["name_zh"] = v
            continue

    return ability_zh


def build_hero_localization(kv_dict):
    """
    从 KV 字典构建英雄本地化数据。
    
    来源：abilities_schinese.txt 中的 npc_dota_hero_xxx:n 键
    （这个格式比 dota_schinese.txt 的 _hype 后缀更可靠）
    
    Args:
        kv_dict: 从 abilities_schinese.txt 解析得到的 KV 字典
    
    Returns:
        dict: hero_key → hero_name_zh
    """
    hero_zh = {}
    for k, v in kv_dict.items():
        # 匹配 npc_dota_hero_xxx:n (不含 persona 变体)
        m = re.match(r"^npc_dota_hero_([a-z_0-9]+):n$", k)
        if m and "_persona" not in k:
            hero_zh[m.group(1)] = v
    return hero_zh


def main():
    """
    主流程：从官方本地化文件解析中文数据，与现有 entities 合并。
    
    步骤：
    1. 解析 KV 格式本地化文件（abilities_schinese.txt, dota_schinese.txt）
    2. 提取技能和英雄的中文名/描述/Lore/神杖/魔晶数据
    3. 处理名称差异（如 antimage vs anti_mage）
    4. 合并到现有 standardized_entities.json
    5. 统计覆盖率并输出示例
    """
    # entity_id 与 Valve 文件之间的命名差异映射表
    # 这些不匹配是由于 Dota2 官方历史遗留或兼容性原因
    HERO_KEY_MAP = {
        # entity_id (去掉 hero_ 前缀) → Valve 文件中 npc_dota_hero_ 后面的部分
        "anti_mage": "antimage",
        "shadow_fiend": "nevermore",
        "vengeful_spirit": "vengefulspirit",
        "windranger": "windrunner",
        "zeus": "zuus",
        "necrophos": "necrolyte",
        "queenof_pain": "queenofpain",
        "wraith_king": "skeleton_king",
        "clockwerk": "rattletrap",
        "natures_prophet": "furion",
        "lifestealer": "life_stealer",
        "doom": "doom_bringer",
        "outworld_devourer": "obsidian_destroyer",
        "treant_protector": "treant",
        "keeperofthe_light": "keeper_of_the_light",
        "io": "wisp",
        "centaur_warrunner": "centaur",
        "magnus": "magnataur",
        "timbersaw": "shredder",
        "underlord": "abyssal_underlord",
        "ring_master": "ringmaster",
    }

    # 1. 解析本地化文件
    print("解析 abilities_schinese.txt ...")
    abilities_kv = parse_valve_kv(ABILITIES_ZH_PATH)
    print(f"  → {len(abilities_kv)} 条键值对")

    print("解析 dota_schinese.txt ...")
    dota_kv = parse_valve_kv(DOTA_ZH_PATH)
    print(f"  → {len(dota_kv)} 条键值对")

    # 2. 构建技能中文名字典: ability_key → {name_zh, desc_zh, lore_zh, scepter_zh, shard_zh}
    ability_zh = build_ability_localization(abilities_kv)

    print(f"\n技能中文数据:")
    has_name = sum(1 for v in ability_zh.values() if v.get("name_zh"))
    has_desc = sum(1 for v in ability_zh.values() if v.get("desc_zh"))
    has_lore = sum(1 for v in ability_zh.values() if v.get("lore_zh"))
    has_scep = sum(1 for v in ability_zh.values() if v.get("scepter_zh"))
    has_shard = sum(1 for v in ability_zh.values() if v.get("shard_zh"))
    print(f"  中文名: {has_name}")
    print(f"  中文描述: {has_desc}")
    print(f"  Lore: {has_lore}")
    print(f"  神杖说明: {has_scep}")
    print(f"  魔晶说明: {has_shard}")

    # 3. 构建英雄中文名字典: hero_key → name_zh
    #    来源: abilities_schinese.txt 中的 "npc_dota_hero_xxx:n" 键
    #    entity_id 与 Valve key 之间存在命名差异，用映射表处理
    HERO_KEY_MAP = {
        # entity_id (去掉 hero_ 前缀) → Valve 文件中 npc_dota_hero_ 后面的部分
        "anti_mage": "antimage",
        "shadow_fiend": "nevermore",
        "vengeful_spirit": "vengefulspirit",
        "windranger": "windrunner",
        "zeus": "zuus",
        "necrophos": "necrolyte",
        "queenof_pain": "queenofpain",
        "wraith_king": "skeleton_king",
        "clockwerk": "rattletrap",
        "natures_prophet": "furion",
        "lifestealer": "life_stealer",
        "doom": "doom_bringer",
        "outworld_devourer": "obsidian_destroyer",
        "treant_protector": "treant",
        "keeperofthe_light": "keeper_of_the_light",
        "io": "wisp",
        "centaur_warrunner": "centaur",
        "magnus": "magnataur",
        "timbersaw": "shredder",
        "underlord": "abyssal_underlord",
        "ring_master": "ringmaster",
    }

    hero_zh = build_hero_localization(abilities_kv)

    print(f"\n英雄中文名 (来自 abilities_schinese.txt): {len(hero_zh)}")
    for k, v in list(hero_zh.items())[:5]:
        print(f"  {k} → {v}")
    print("  ...")

    # 4. 加载现有 entities
    with open(ENTITIES_PATH, "r", encoding="utf-8") as f:
        entities = json.load(f)
    print(f"\n现有 entities: {len(entities)}")

    # 5. 合并
    updated_hero = 0
    updated_ability_name = 0
    updated_ability_desc = 0

    for entity in entities:
        eid = entity["entity_id"]
        etype = entity["entity_type"]

        if etype == "hero" and eid.startswith("hero_"):
            hero_key = eid[len("hero_"):]
            # 先直接匹配，再查映射表
            valve_key = HERO_KEY_MAP.get(hero_key, hero_key)
            zh_name = hero_zh.get(valve_key)
            if zh_name:
                old = entity.get("canonical_name_zh", "")
                if old != zh_name:
                    entity["canonical_name_zh"] = zh_name
                    # 更新 aliases
                    if zh_name not in entity.get("aliases", []):
                        entity.setdefault("aliases", []).append(zh_name)
                    updated_hero += 1

        elif etype == "ability" and eid.startswith("ability_"):
            ability_key = eid[len("ability_"):]
            zh_data = ability_zh.get(ability_key, {})

            if zh_data.get("name_zh"):
                old_name = entity.get("canonical_name_zh", "")
                new_name = zh_data["name_zh"]
                if old_name != new_name:
                    entity["canonical_name_zh"] = new_name
                    if new_name not in entity.get("aliases", []):
                        entity.setdefault("aliases", []).append(new_name)
                    updated_ability_name += 1

            if zh_data.get("desc_zh"):
                entity["description_zh"] = zh_data["desc_zh"]
                updated_ability_desc += 1

            # 额外信息
            if zh_data.get("lore_zh"):
                entity["lore_zh"] = zh_data["lore_zh"]
            if zh_data.get("scepter_zh"):
                entity["scepter_desc_zh"] = zh_data["scepter_zh"]
            if zh_data.get("shard_zh"):
                entity["shard_desc_zh"] = zh_data["shard_zh"]

    print(f"\n合并结果:")
    print(f"  英雄中文名更新: {updated_hero}")
    print(f"  技能中文名更新: {updated_ability_name}")
    print(f"  技能中文描述更新: {updated_ability_desc}")

    # 6. 写回
    with open(ENTITIES_PATH, "w", encoding="utf-8") as f:
        json.dump(entities, f, ensure_ascii=False, indent=2)
    print(f"\n写入: {ENTITIES_PATH}")

    # 7. 统计最终覆盖率
    heroes = [e for e in entities if e["entity_type"] == "hero"]
    abilities = [e for e in entities if e["entity_type"] == "ability"]

    h_has_zh = sum(1 for e in heroes if e.get("canonical_name_zh") and "(待补充)" not in e.get("canonical_name_zh", ""))
    a_has_zh_name = sum(1 for e in abilities if e.get("canonical_name_zh") and "(待补充)" not in e.get("canonical_name_zh", ""))
    a_has_zh_desc = sum(1 for e in abilities if e.get("description_zh"))

    print(f"\n最终覆盖率:")
    print(f"  英雄中文名: {h_has_zh}/{len(heroes)} ({h_has_zh/len(heroes)*100:.1f}%)")
    print(f"  技能中文名: {a_has_zh_name}/{len(abilities)} ({a_has_zh_name/len(abilities)*100:.1f}%)")
    print(f"  技能中文描述: {a_has_zh_desc}/{len(abilities)} ({a_has_zh_desc/len(abilities)*100:.1f}%)")

    # 8. 示例展示
    print("\n===== 示例 =====")
    samples = ["ability_axe_counter_helix", "ability_crystal_maiden_crystal_nova",
               "ability_juggernaut_blade_fury", "hero_axe", "hero_crystal_maiden"]
    for sid in samples:
        e = next((e for e in entities if e["entity_id"] == sid), None)
        if e:
            print(f"\n{e['entity_id']}:")
            print(f"  英文: {e.get('canonical_name_en')}")
            print(f"  中文: {e.get('canonical_name_zh')}")
            if e.get("description_zh"):
                desc = e["description_zh"]
                print(f"  描述: {desc[:80]}{'...' if len(desc) > 80 else ''}")
            if e.get("scepter_desc_zh"):
                print(f"  神杖: {e['scepter_desc_zh'][:60]}...")


if __name__ == "__main__":
    main()
