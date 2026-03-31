"""测量中央技能池各行图标的精确像素坐标"""
import cv2
import numpy as np

img = cv2.imread('tests/tmp_img/5.png')


def find_icon_groups(zone, x_offset, y_offset, min_brightness=55, min_width=60, gap_threshold=25):
    """扫描亮色连续区域，找图标内容位置"""
    gray = cv2.cvtColor(zone, cv2.COLOR_BGR2GRAY)
    col_mean = np.mean(gray, axis=0)
    bright = np.where(col_mean > min_brightness)[0]
    if len(bright) == 0:
        return []
    groups = []
    start = prev = bright[0]
    for c in bright[1:]:
        if c - prev > gap_threshold:
            groups.append((start + x_offset, prev + x_offset))
            start = c
        prev = c
    groups.append((start + x_offset, prev + x_offset))
    return [(s, e) for s, e in groups if e - s >= min_width]


print("=== 终极技能各行 ===")
# 行1: y≈324-456
for row_y, label in [(324, "大招行1"), (476, "大招行2")]:
    zone = img[row_y:row_y+132, 1300:2600]
    groups = find_icon_groups(zone, 1300, row_y)
    print(f"{label} (y={row_y}):")
    for i, (s, e) in enumerate(groups):
        print(f"  icon{i+1}: x={s}-{e} w={e-s+1} center_x={(s+e)//2}")

print()
print("=== 标准技能各行（用户提供：第1行y=685，第6行y=1517，间距≈166）===")
for row_idx, row_y in enumerate([685, 851, 1017, 1184, 1350, 1517]):
    zone = img[row_y:row_y+90, 1100:2600]
    groups = find_icon_groups(zone, 1100, row_y, min_brightness=50, min_width=50, gap_threshold=20)
    print(f"普通行{row_idx+1} (y={row_y}):")
    for i, (s, e) in enumerate(groups):
        print(f"  icon{i+1}: x={s}-{e} w={e-s+1} center_x={(s+e)//2}")
