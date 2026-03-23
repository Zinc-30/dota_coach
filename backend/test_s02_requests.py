import requests
import json
import time
import sys

API_URL = "http://127.0.0.1:8000/api/v1/entities/search"

queries = [
    # 精确匹配（中、英）
    ("Axe", "hero", "精确英文名"),
    ("斧王", "hero", "精确中文名"),
    ("Mana Break", "ability", "精确技能英文"),
    
    # 别名/缩写匹配
    ("AM", "hero", "英文缩写 (Anti-Mage)"),
    ("FW", "hero", "拼音首字母 (斧王)"),
    ("CM", "hero", "英文缩写 (Crystal Maiden)"),
    ("ES", "hero", "英文缩写 (Earthshaker)"),
    
    # 俗称/常用名匹配
    ("胖子", "hero", "中文俗称 (屠夫)"),
    ("卡尔", "hero", "中文常用名 (Invoker)"),
    ("白牛", "hero", "中文俗称 (Spirit Breaker) - 假设数据里有"),
    ("风行", "hero", "中文缩写 (Windranger/风行者)"),
    
    # 前缀匹配 (英文)
    ("Anti", "hero", "前缀匹配"),
    ("Cry", "hero", "前缀匹配"),
    
    # 前缀/分词匹配 (中文)
    ("反", "hero", "中文字符前缀"),
    ("斧", "hero", "中文字符前缀"),
    
    # 模糊匹配 (子串)
    ("mage", "hero", "英文子串 (Anti-Mage)"),
    ("seeker", "hero", "英文子串 (Bloodseeker)"),
    ("魔", "hero", "中文子串 (血魔/影魔)"),
    
    # 无匹配
    ("xxxxxx", "all", "无结果"),
    
    # 过滤测试
    ("Axe", "ability", "类型过滤 (英雄搜技能，应返回为空或相关技能)"),
    ("blink", "ability", "技能搜索")
]

print("S02: 实体搜索请求验证 (共 {} 个样例)".format(len(queries)))
print("-" * 60)

results_evidence = []

try:
    for q, t, desc in queries:
        params = {"q": q, "limit": 3}
        if t != "all":
            params["type"] = t
            
        resp = requests.get(API_URL, params=params)
        data = resp.json()
        
        results = data.get("results", [])
        total = data.get("total", 0)
        
        top_result = results[0] if results else None
        
        record = {
            "query": q,
            "type_filter": t,
            "desc": desc,
            "total_hits": total,
            "top_match": top_result["canonical_name_zh"] + " / " + top_result["canonical_name_en"] if top_result else "None",
            "matched_by": top_result["matched_by"] if top_result else "None",
            "score": round(top_result["score"], 2) if top_result else 0
        }
        results_evidence.append(record)
        
        print(f"Q: '{q}' ({desc}) -> Total: {total}")
        if top_result:
            print(f"  -> Top: {record['top_match']} [By: {record['matched_by']}, Score: {record['score']}]")
        else:
            print(f"  -> No results")
        print()
        
    # 保存结果供 check-in 用
    with open('/tmp/s02_evidence.json', 'w', encoding='utf-8') as f:
        json.dump(results_evidence, f, ensure_ascii=False, indent=2)

except requests.exceptions.ConnectionError:
    print("API 服务器未启动，请先运行: python -m uvicorn backend.app:app &")
    sys.exit(1)

