"""根据每行实测坐标，绘制中央技能池的精确识别框"""
import cv2
import numpy as np

img = cv2.imread('tests/tmp_img/5.png')
vis = img.copy()

# ================================================================
# 标准技能：6行 × (1英雄 + 3技能 + 3技能 + 1英雄) = 每行8个
# 实测每行的起始x坐标（左缘），透视效果使下方行的图标更宽
# 格式: [hero_left, ab1, ab2, ab3, ab4, ab5, ab6, hero_right]
# ================================================================
STD_ROWS = [
    # (y_start, [x positions], icon_width, icon_height)
    (685,  [1240, 1433, 1592, 1755, 1947, 2116, 2269, 2474], 115, 90),
    (851,  [1219, 1424, 1577, 1741, 1947, 2122, 2280, 2491], 118, 95),
    (1017, [None, 1407, 1566, 1734, 2009, 2129, 2293, 2510], 122, 100),
    (1184, [1170, 1389, 1553, 1785, 1949, 2136, 2305, 2531], 128, 108),
    (1350, [None, 1375, 1541, 1715, 1950, 2142, 2317, 2549], 135, 115),
    (1517, [1124, 1357, 1530, 1709, 1951, 2149, 2330, None], 142, 120),
]

# 颜色：英雄=洋红，技能=黄色
HERO_COLOR = (255, 50, 200)
ABILITY_COLOR = (0, 220, 255)

for row_y, xs, w, h in STD_ROWS:
    for col_idx, x in enumerate(xs):
        if x is None:
            continue
        if col_idx == 0 or col_idx == 7:
            color = HERO_COLOR
            label = 'H'
        else:
            color = ABILITY_COLOR
            ab_num = col_idx  # 1-6
            label = f'{ab_num}'
        cv2.rectangle(vis, (x, row_y), (x + w, row_y + h), color, 3)
        cv2.putText(vis, label, (x + 5, row_y + min(60, h - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

# ================================================================
# 终极技能：2行 × 6列，y≈324和476，从实测数据推算
# 大招行1: icon1 x=1379, 各图标间距约192px
# 大招行2: 数据不完整，用估算
# ================================================================
ULT_ICONS_ROW1 = [1379, 1573, 1748, 1940, 2135, 2350]
ULT_ICONS_ROW2 = [1375, 1560, 1745, 1940, 2125, 2310]
ULT_Y = [324, 476]
ULT_W = 132
ULT_H = 132
ULT_COLOR = (50, 200, 50)

for row_idx, (row_y, xs) in enumerate(zip(ULT_Y, [ULT_ICONS_ROW1, ULT_ICONS_ROW2])):
    for col_idx, x in enumerate(xs):
        cv2.rectangle(vis, (x, row_y), (x + ULT_W, row_y + ULT_H), ULT_COLOR, 3)
        cv2.putText(vis, f'U{col_idx+1}', (x + 5, row_y + 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, ULT_COLOR, 2)

# 缩放到1080p输出
vis_out = cv2.resize(vis, (1920, 1080))
cv2.imwrite('tests/tmp_img/_calibrate_v2.png', vis_out)
print("已保存 _calibrate_v2.png")
