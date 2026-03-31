"""
对 tests/tmp_img 下 PNG 调用当前 S05 识别逻辑，检查 DraftState 是否随图像变化。
用法（项目根目录）: uv run python scripts/check_tmp_img_recognition.py
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from api.v1.recognition import RecognitionRequest, recognize_screenshot  # noqa: E402


async def main() -> None:
    img_dir = ROOT / "tests" / "tmp_img"
    pngs = sorted(img_dir.glob("*.png"))
    if not pngs:
        print("未找到 tests/tmp_img/*.png")
        sys.exit(1)

    hashes: list[tuple[str, str]] = []
    for p in pngs:
        b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
        resp = await recognize_screenshot(RecognitionRequest(image_base64=b64))
        if not resp.success or not resp.draft_state:
            print(f"{p.name}: FAILED {resp.error}")
            continue
        dumped = json.dumps(resp.draft_state.model_dump(), sort_keys=True, ensure_ascii=False)
        h = hashlib.sha256(dumped.encode("utf-8")).hexdigest()[:16]
        hashes.append((p.name, h))
        print(f"{p.name}: success, draft_state_sha256[:16]={h}, abilities={len(resp.draft_state.available_abilities)}")

    uniq = len({h for _, h in hashes})
    if uniq <= 1 and len(hashes) > 1:
        print("\n结论: 多张图 DraftState 相同 —— 请检查识别流水线是否接好。")
    elif len(hashes) == len(pngs) and uniq == len(hashes):
        print("\n结论: 各图 DraftState 不同 —— 识别结果随图像变化。")


if __name__ == "__main__":
    asyncio.run(main())
