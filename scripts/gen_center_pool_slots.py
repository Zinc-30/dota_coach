"""
从 _slot_defs.json 生成供 anchor_registry.py 使用的 Python 代码片段。
归一化坐标（除以 3840/2160）。
"""
import json

W, H = 3840, 2160

with open('tests/tmp_img/_slot_defs.json', encoding='utf-8') as f:
    slots = json.load(f)

print("# ---- 自动生成：中央技能池直接槽坐标 (from color detection) ----")
print("# 格式：DirectSlot(slot_key, region_key, BBoxPct(x,y,w,h))")
print()
print("def _build_center_pool_slots() -> List[DirectSlot]:")
print("    W, H = 3840, 2160")
print("    return [")

for s in slots:
    key   = s['key']
    x, y  = s['x'], s['y']
    w, h  = s['w'], s['h']
    # 判断 region_key
    if key.startswith('ult_'):
        rk = 'ult_pool'
        sk = key.replace('ult_r', 'ultimate_').replace('_c', '_')
    elif key.startswith('pool_hero_left_'):
        rk = 'pool_heroes_left'
        row = key.split('_')[-1]
        sk = f'pool_hero_left_{row}'
    elif key.startswith('pool_hero_right_'):
        rk = 'pool_heroes_right'
        row = key.split('_')[-1]
        sk = f'pool_hero_right_{row}'
    else:  # std_rN_cM
        parts = key.split('_')  # ['std', 'r1', 'c3']
        rk = 'std_pool'
        sk = f'std_ability_{parts[1][1:]}_{parts[2][1:]}'  # std_ability_1_3

    xp = round(x / W, 6)
    yp = round(y / H, 6)
    wp = round(w / W, 6)
    hp = round(h / H, 6)
    print(f"        DirectSlot('{sk}', '{rk}', BBoxPct({xp}, {yp}, {wp}, {hp})),")

print("    ]")
print()
print("_CENTER_POOL_SLOTS = _build_center_pool_slots()")
