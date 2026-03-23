"""
S04 Icon Downloader and Cache Manager

Downloads hero and ability icons from OpenDota and Dota2 CDN,
caching them locally.
"""

import os
import json
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, List, Dict

class IconDownloader:
    """Manages icon cache and network fetch."""

    DOTA2_CDN = "https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/abilities/"
    OPENDOTA_HEROES_CDN = "https://api.opendota.com/apps/dota2/images/dota_react/heroes/"

    def __init__(self, cache_dir: str = "data/raw/icon_cache"):
        self.cache_dir = cache_dir
        self.hero_dir = os.path.join(cache_dir, "heroes")
        self.ability_dir = os.path.join(cache_dir, "abilities")

        Path(self.hero_dir).mkdir(parents=True, exist_ok=True)
        Path(self.ability_dir).mkdir(parents=True, exist_ok=True)

    def get_icon_path(self, entity_id: str) -> Optional[str]:
        """Returns the absolute path to a cached icon if it exists."""
        if entity_id.startswith("hero_"):
            p = os.path.join(self.hero_dir, f"{entity_id}.png")
        elif entity_id.startswith("ability_"):
            p = os.path.join(self.ability_dir, f"{entity_id}.png")
        else:
            return None
        
        return os.path.abspath(p) if os.path.exists(p) else None

    def fetch_hero_icon(self, entity_id: str, name_stem: str) -> Optional[str]:
        """Fetch and cache a hero icon."""
        url = f"{self.OPENDOTA_HEROES_CDN}{name_stem}.png"
        return self._download_file(url, os.path.join(self.hero_dir, f"{entity_id}.png"))

    def fetch_ability_icon(self, entity_id: str, name_stem: str) -> Optional[str]:
        """Fetch and cache an ability icon."""
        url = f"{self.DOTA2_CDN}{name_stem}.png"
        return self._download_file(url, os.path.join(self.ability_dir, f"{entity_id}.png"))

    def _download_file(self, url: str, dest_path: str) -> Optional[str]:
        """Download to file with basic error handling."""
        if os.path.exists(dest_path):
            return dest_path
            
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response:
                if response.getcode() == 200:
                    data = response.read()
                    with open(dest_path, "wb") as f:
                        f.write(data)
                    return dest_path
        except urllib.error.URLError:
            pass # Network error or 404
        return None

    def download_missing_icons(self, entities: List[Dict]) -> None:
        """Download icons for all standard entities if missing."""
        for e in entities:
            e_id = e.get("entity_id", "")
            
            # Check cache
            if self.get_icon_path(e_id):
                continue
                
            e_type = e.get("entity_type")
            e_name = e.get("canonical_name_en", "").lower().replace(" ", "_").replace("-", "")
            
            if e_type == "hero":
                stem = e_id.replace("hero_", "")
                self.fetch_hero_icon(e_id, stem)
            elif e_type == "ability":
                # Typical format: ability_hero_name_skill_name -> extract skill_name
                # Usually DOTA CDN expects the actual skill name. 
                # For simplicity, extract the last part or use entity_id without "ability_"
                stem = e_id.replace("ability_", "")
                self.fetch_ability_icon(e_id, stem)

