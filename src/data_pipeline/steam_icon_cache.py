"""
从 Steam CDN 拉取英雄/技能图标到本地缓存，供识别比对。
路径: data/raw/icon_cache/{heroes,abilities}/{entity_id}.png
"""

from __future__ import annotations

import os
from typing import Optional

import requests

HERO_URL = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes/{key}.png"
ABILITY_URL = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/abilities/{key}_lg.png"


def steam_url_for_entity(entity_id: str, entity_type: str) -> Optional[str]:
    if entity_type == "hero" and entity_id.startswith("hero_"):
        return HERO_URL.format(key=entity_id[len("hero_") :])
    if entity_type == "ability" and entity_id.startswith("ability_"):
        return ABILITY_URL.format(key=entity_id[len("ability_") :])
    return None


class SteamIconCache:
    def __init__(self, icon_root: str):
        self.icon_root = icon_root
        os.makedirs(os.path.join(icon_root, "heroes"), exist_ok=True)
        os.makedirs(os.path.join(icon_root, "abilities"), exist_ok=True)

    def file_path(self, entity_id: str, entity_type: str) -> str:
        folder = "heroes" if entity_type == "hero" else "abilities"
        return os.path.join(self.icon_root, folder, f"{entity_id}.png")

    def ensure_png(self, entity_id: str, entity_type: str, timeout: float = 12.0) -> bool:
        path = self.file_path(entity_id, entity_type)
        if os.path.isfile(path) and os.path.getsize(path) > 80:
            return True
        url = steam_url_for_entity(entity_id, entity_type)
        if not url:
            return False
        try:
            r = requests.get(url, timeout=timeout)
            if r.status_code != 200 or len(r.content) < 80:
                return False
            with open(path, "wb") as f:
                f.write(r.content)
            return True
        except OSError:
            return False
        except requests.RequestException:
            return False
