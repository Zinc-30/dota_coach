"""
从颜色检测结果中提取精确坐标，
生成校准图并输出供 anchor_registry.py 使用的直接坐标表。
"""
import cv2
import numpy as np
import json

img = cv2.imread('tests/tmp_img/5.png')

# -----------------------------------------------------------------------
# 与 detect_icon_bounds.py 相同的检测逻辑，但增加尺寸过滤
# -----------------------------------------------------------------------
ROI_X1, ROI_Y1 = 1100, 280
ROI_X2, ROI_Y2 = 2700, 1700

center = img[ROI_Y1:ROI_Y2, ROI_X1:ROI_X2]
hsv = cv2.cvtColor(center, cv2.COLOR_BGR2HSV)
sat = hsv[:, :, 1]
val = hsv[:, :, 2]
color_mask = ((sat > 60) & (val > 40)).astype(np.uint8) * 255

k_erode  = np.ones((3, 3), np.uint8)
k_dilate = np.ones((8, 8), np.uint8)
mask = cv2.erode(color_mask, k_erode, iterations=1)
mask = cv2.dilate(mask, k_dilate, iterations=2)

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

icons = []
for c in contours:
    x, y, w, h = cv2.boundingRect(c)
    # 严格过滤：宽高均 >= 90px，接近正方形
    if w >= 90 and h >= 90 and w <= 230 and h <= 230:
        aspect = w / max(h, 1)
        if 0.55 <= aspect <= 1.8:
            icons.append({
                'x': x + ROI_X1,
                'y': y + ROI_Y1,
                'w': w,
                'h': h,
                'cx': x + ROI_X1 + w // 2,
                'cy': y + ROI_Y1 + h // 2,
            })

icons.sort(key=lambda ic: (ic['cy'] // 100, ic['cx']))

# 按行分组
rows = []
cur_row = []
for ic in icons:
    if cur_row and abs(ic['cy'] - cur_row[-1]['cy']) > 80:
        rows.append(sorted(cur_row, key=lambda i: i['cx']))
        cur_row = []
    cur_row.append(ic)
if cur_row:
    rows.append(sorted(cur_row, key=lambda i: i['cx']))

# -----------------------------------------------------------------------
# 分类各行
# Row 1 (y≈329): 终极技能第1行 (6个)
# Row 2 (y≈514): 终极技能第2行 (6个)
# Row 3-5 (y≈668,812,950): 标准技能第1-3行 (每行8个: 1H+6A+1H)
# Row 6-8 (y≈1180,1339,1518): 标准技能第4-6行
# -----------------------------------------------------------------------

print(f"共检测 {len(icons)} 个图标，分 {len(rows)} 行\n")
for ri, row in enumerate(rows):
    avg_y = int(np.mean([ic['y'] for ic in row]))
    print(f"行{ri+1} y≈{avg_y}: {len(row)} 个图标  xs={[ic['x'] for ic in row]}")

# -----------------------------------------------------------------------
# 生成校准可视化
# -----------------------------------------------------------------------
vis = img.copy()
W_IMG, H_IMG = 3840, 2160

COLORS = {
    'ult':   (50, 230, 50),    # 绿 - 大招
    'hero':  (200, 50, 220),   # 紫 - 英雄
    'std':   (0, 230, 255),    # 黄 - 标准技能
}

slot_defs = []  # 用于输出坐标

for ri, row in enumerate(rows):
    avg_y = int(np.mean([ic['y'] for ic in row]))
    n = len(row)

    if ri < 2:  # 终极技能
        row_type = 'ult'
        for ci, ic in enumerate(row):
            label = f'U{ri*6+ci+1}'
            color = COLORS['ult']
            cv2.rectangle(vis, (ic['x'], ic['y']),
                          (ic['x']+ic['w'], ic['y']+ic['h']), color, 3)
            cv2.putText(vis, label, (ic['x']+5, ic['y']+ic['h']-8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, color, 2)
            slot_defs.append({
                'key': f'ult_r{ri+1}_c{ci+1}',
                'x': ic['x'], 'y': ic['y'], 'w': ic['w'], 'h': ic['h']
            })

    else:  # 标准技能行 (8个: 英雄+6技能+英雄 或 7个: 无一侧英雄)
        std_row = ri - 2 + 1  # 标准行编号 1-6
        # 按x位置判断：左端和右端是英雄，中间6个是技能
        # 左英雄: 最左侧图标 (如果x < 1300)
        # 右英雄: 最右侧图标 (如果x > 2400)
        abilities = []
        hero_left = None
        hero_right = None
        for ic in row:
            if ic['cx'] < 1380:
                hero_left = ic
            elif ic['cx'] > 2420:
                hero_right = ic
            else:
                abilities.append(ic)

        if hero_left:
            cv2.rectangle(vis, (hero_left['x'], hero_left['y']),
                          (hero_left['x']+hero_left['w'], hero_left['y']+hero_left['h']),
                          COLORS['hero'], 3)
            cv2.putText(vis, f'HL{std_row}', (hero_left['x']+3, hero_left['y']+hero_left['h']-8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, COLORS['hero'], 2)
            slot_defs.append({'key': f'pool_hero_left_{std_row}',
                              'x': hero_left['x'], 'y': hero_left['y'],
                              'w': hero_left['w'], 'h': hero_left['h']})

        for ci, ic in enumerate(abilities):
            label = f'S{std_row}-{ci+1}'
            cv2.rectangle(vis, (ic['x'], ic['y']),
                          (ic['x']+ic['w'], ic['y']+ic['h']), COLORS['std'], 3)
            cv2.putText(vis, label, (ic['x']+3, ic['y']+ic['h']-8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLORS['std'], 2)
            slot_defs.append({'key': f'std_r{std_row}_c{ci+1}',
                              'x': ic['x'], 'y': ic['y'], 'w': ic['w'], 'h': ic['h']})

        if hero_right:
            cv2.rectangle(vis, (hero_right['x'], hero_right['y']),
                          (hero_right['x']+hero_right['w'], hero_right['y']+hero_right['h']),
                          COLORS['hero'], 3)
            cv2.putText(vis, f'HR{std_row}', (hero_right['x']+3, hero_right['y']+hero_right['h']-8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, COLORS['hero'], 2)
            slot_defs.append({'key': f'pool_hero_right_{std_row}',
                              'x': hero_right['x'], 'y': hero_right['y'],
                              'w': hero_right['w'], 'h': hero_right['h']})

vis_out = cv2.resize(vis, (1920, 1080))
cv2.imwrite('tests/tmp_img/_calibrate_v3.png', vis_out)
print(f"\n已保存 _calibrate_v3.png，共定义 {len(slot_defs)} 个槽位")

# 输出 JSON 供后续使用
with open('tests/tmp_img/_slot_defs.json', 'w', encoding='utf-8') as f:
    json.dump(slot_defs, f, ensure_ascii=False, indent=2)
print("坐标已保存 → tests/tmp_img/_slot_defs.json")
