"""
用HSV饱和度自动检测中央技能池和英雄列中彩色图标的精确边界。
灰色边框 → 低饱和度；彩色图标内容 → 高饱和度
"""
import cv2
import numpy as np
import json

img = cv2.imread('tests/tmp_img/5.png')
H, W = img.shape[:2]

# -----------------------------------------------------------------------
# Step1: 在中央区域提取高饱和度掩膜
# -----------------------------------------------------------------------
# 中央技能池大致范围 (全图, 4K)
ROI_X1, ROI_Y1 = 1100, 280
ROI_X2, ROI_Y2 = 2700, 1700

center = img[ROI_Y1:ROI_Y2, ROI_X1:ROI_X2]
hsv = cv2.cvtColor(center, cv2.COLOR_BGR2HSV)

# 高饱和度 = 彩色图标内容；低饱和度 = 灰色边框/背景
sat = hsv[:, :, 1]
val = hsv[:, :, 2]

# 彩色 = 饱和度 > 60 且 亮度 > 40
color_mask = ((sat > 60) & (val > 40)).astype(np.uint8) * 255

# 形态学：先腐蚀去噪，再膨胀连接
k_erode  = np.ones((3, 3), np.uint8)
k_dilate = np.ones((8, 8), np.uint8)
mask = cv2.erode(color_mask, k_erode, iterations=1)
mask = cv2.dilate(mask, k_dilate, iterations=2)

# -----------------------------------------------------------------------
# Step2: 找连通区域，过滤掉太小或太大的
# -----------------------------------------------------------------------
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

icons = []
for c in contours:
    x, y, w, h = cv2.boundingRect(c)
    area = w * h
    aspect = w / max(h, 1)
    # 过滤：宽高各在 50~250px，接近正方形
    if 50 <= w <= 250 and 50 <= h <= 250 and 0.4 <= aspect <= 2.5:
        icons.append({
            'x': x + ROI_X1,
            'y': y + ROI_Y1,
            'w': w,
            'h': h,
            'cx': x + ROI_X1 + w // 2,
            'cy': y + ROI_Y1 + h // 2,
        })

# 按 y 分行，再按 x 排序
icons.sort(key=lambda ic: (ic['cy'] // 100, ic['cx']))

# -----------------------------------------------------------------------
# Step3: 可视化
# -----------------------------------------------------------------------
vis = img.copy()
for i, ic in enumerate(icons):
    x, y, w, h = ic['x'], ic['y'], ic['w'], ic['h']
    cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), 3)
    cv2.putText(vis, f'{i}', (x + 3, y + 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

# 缩到 1080p
vis_out = cv2.resize(vis, (1920, 1080))
cv2.imwrite('tests/tmp_img/_icon_detect.png', vis_out)

# -----------------------------------------------------------------------
# Step4: 打印坐标统计
# -----------------------------------------------------------------------
print(f"检测到 {len(icons)} 个彩色图标\n")

# 按行分组（y差距 < 60px 算同一行）
rows = []
cur_row = []
for ic in icons:
    if cur_row and abs(ic['cy'] - cur_row[-1]['cy']) > 80:
        rows.append(cur_row)
        cur_row = []
    cur_row.append(ic)
if cur_row:
    rows.append(cur_row)

for ri, row in enumerate(rows):
    row_y = [ic['y'] for ic in row]
    row_h = [ic['h'] for ic in row]
    avg_y = int(np.mean(row_y))
    avg_h = int(np.mean(row_h))
    xs = [ic['x'] for ic in row]
    ws = [ic['w'] for ic in row]
    print(f"行{ri+1} (avg_y={avg_y}, avg_h={avg_h}): {len(row)} 个图标")
    for j, ic in enumerate(row):
        print(f"  [{j}] x={ic['x']} w={ic['w']} cx={ic['cx']}")
    print()

print("可视化已保存 → tests/tmp_img/_icon_detect.png")
