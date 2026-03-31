#!/usr/bin/env python3
"""
真实截图识别测试：用 tests/tmp_img/1-5.png 验证完整识别流水线。

用法：
  .venv/bin/python scripts/test_real_recognition.py              # 测试全部 5 张
  .venv/bin/python scripts/test_real_recognition.py 1             # 只测第 1 张
  .venv/bin/python scripts/test_real_recognition.py path/to/img   # 测指定文件
"""
import json
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))
IMG_DIR = os.path.join(PROJECT_ROOT, "tests", "tmp_img")


def test_single_image(img_path: str, pipeline_func):
    """测试单张截图，返回摘要字典。"""
    with open(img_path, "rb") as f:
        image_bytes = f.read()

    t0 = time.perf_counter()
    result = pipeline_func(image_bytes, "ability_draft", "7.36")
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    name = os.path.basename(img_path)

    if not result.get("success"):
        return {
            "image": name,
            "success": False,
            "error": result.get("error"),
            "elapsed_ms": elapsed_ms,
        }

    slots = result.get("slots", {})
    extras = result.get("draft_extras", {})
    diag = result.get("diagnostics", {})

    matched = {k: v for k, v in slots.items() if v.get("entity_id")}
    empty = {k: v for k, v in slots.items() if not v.get("entity_id")}
    confs = [v["confidence"] for v in matched.values()]

    pool = extras.get("available_abilities", [])
    pool_filled = [a for a in pool if a]
    heroes = {k: v for k, v in extras.get("hero_by_player", {}).items() if v}
    review_slots = extras.get("needs_review_slots", [])

    return {
        "image": name,
        "success": True,
        "elapsed_ms": elapsed_ms,
        "total_slots": len(slots),
        "matched": len(matched),
        "empty": len(empty),
        "pool_filled": f"{len(pool_filled)}/{len(pool)}",
        "heroes_detected": len(heroes),
        "heroes": heroes,
        "conf_min": round(min(confs), 3) if confs else 0,
        "conf_avg": round(sum(confs) / len(confs), 3) if confs else 0,
        "conf_max": round(max(confs), 3) if confs else 0,
        "needs_review": len(review_slots),
        "warnings": diag.get("warnings", []),
        "image_wh": diag.get("image_wh"),
    }


def print_summary(s: dict):
    """打印单张图片的测试摘要。"""
    name = s["image"]
    if not s["success"]:
        print(f"  [{name}] FAIL: {s['error']} ({s['elapsed_ms']}ms)")
        return

    print(f"  [{name}] OK {s['elapsed_ms']}ms")
    print(f"    slots: {s['total_slots']} (matched={s['matched']}, empty={s['empty']})")
    print(f"    pool: {s['pool_filled']}  heroes: {s['heroes_detected']}/10")
    print(f"    confidence: min={s['conf_min']} avg={s['conf_avg']} max={s['conf_max']}")
    print(f"    needs_review: {s['needs_review']}")

    if s["heroes"]:
        for hk, hv in list(s["heroes"].items())[:5]:
            print(f"      {hk}: {hv}")
    if s.get("warnings"):
        print(f"    warnings: {len(s['warnings'])}")


def main():
    # 确定要测试的图片
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.isdigit():
            paths = [os.path.join(IMG_DIR, f"{arg}.png")]
        else:
            paths = [arg]
    else:
        paths = [os.path.join(IMG_DIR, f"{i}.png") for i in range(1, 6)]

    # 检查文件
    for p in paths:
        if not os.path.isfile(p):
            print(f"ERROR: 文件不存在: {p}")
            sys.exit(1)

    # 加载流水线
    print("=== 真实截图识别测试 ===\n")
    print("[1] 加载识别流水线 ...")
    try:
        from data_pipeline.recognition_pipeline import run_screenshot_recognition
        print("  OK")
    except ImportError as e:
        print(f"  FAIL: {e}")
        sys.exit(1)

    # 检查图标缓存
    icon_root = os.path.join(PROJECT_ROOT, "data", "raw", "icon_cache")
    heroes_dir = os.path.join(icon_root, "heroes")
    abilities_dir = os.path.join(icon_root, "abilities")
    h_count = len([f for f in os.listdir(heroes_dir) if f.endswith(".png")]) if os.path.isdir(heroes_dir) else 0
    a_count = len([f for f in os.listdir(abilities_dir) if f.endswith(".png")]) if os.path.isdir(abilities_dir) else 0
    print(f"  图标缓存: heroes={h_count}, abilities={a_count}")
    if h_count == 0 or a_count == 0:
        print("  WARNING: 图标缓存不完整，首次运行会从 Steam CDN 下载（耗时较长）")

    # 测试每张图片
    print(f"\n[2] 测试 {len(paths)} 张截图 ...\n")
    results = []
    for p in paths:
        s = test_single_image(p, run_screenshot_recognition)
        print_summary(s)
        results.append(s)
        print()

    # 汇总
    ok = sum(1 for r in results if r["success"])
    print(f"=== 汇总: {ok}/{len(results)} 成功 ===")
    if all(r["success"] for r in results):
        avg_conf = sum(r["conf_avg"] for r in results) / len(results)
        total_review = sum(r["needs_review"] for r in results)
        print(f"  平均 confidence: {avg_conf:.3f}")
        print(f"  总 needs_review: {total_review}")


if __name__ == "__main__":
    main()
