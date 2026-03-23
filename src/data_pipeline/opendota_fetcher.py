"""
OpenDota API Data Fetcher

Responsible for fetching and caching hero/ability data from OpenDota constants.
"""

import json
import os
from typing import Dict, List, Any
from pathlib import Path
import requests


class OpenDotaFetcher:
    """Fetch and cache OpenDota constants"""
    
    BASE_URL = "https://api.opendota.com/api"
    
    def __init__(self, cache_dir: str = None):
        """
        Initialize fetcher with optional cache directory
        
        Args:
            cache_dir: Directory to store cached JSON files. Defaults to data/raw/
        """
        if cache_dir is None:
            cache_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                'data', 'raw'
            )
        self.cache_dir = cache_dir
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
    
    def fetch_abilities(self, use_cache: bool = True) -> Dict[str, Dict[str, Any]]:
        """
        Fetch abilities from OpenDota
        
        Returns:
            Dict keyed by ability_name: {id: int, name: str, ...}
        """
        return self._fetch_constant('abilities', use_cache)
    
    def fetch_heroes(self, use_cache: bool = True) -> Dict[int, Dict[str, Any]]:
        """
        Fetch heroes from OpenDota
        
        Returns:
            Dict keyed by hero_id: {id: int, name: str, localized_name: str, ...}
        """
        return self._fetch_constant('heroes', use_cache)
    
    def _fetch_constant(self, constant_type: str, use_cache: bool = True) -> Dict:
        """Generic constant fetcher with caching"""
        
        cache_file = os.path.join(self.cache_dir, f'opendota_{constant_type}.json')
        
        # Try cache first
        if use_cache and os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Fetch from API
        url = f"{self.BASE_URL}/constants/{constant_type}"
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Cache to file
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            return data
        except Exception as e:
            raise RuntimeError(f"Failed to fetch {constant_type} from OpenDota: {e}")
    
    @staticmethod
    def load_cached_abilities(cache_dir: str = None) -> Dict[str, Dict[str, Any]]:
        """Load abilities from cache without API call"""
        if cache_dir is None:
            cache_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                'data', 'raw'
            )
        
        cache_file = os.path.join(cache_dir, 'opendota_abilities.json')
        if not os.path.exists(cache_file):
            return {}
        
        with open(cache_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @staticmethod
    def load_cached_heroes(cache_dir: str = None) -> Dict[int, Dict[str, Any]]:
        """Load heroes from cache without API call"""
        if cache_dir is None:
            cache_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
                'data', 'raw'
            )
        
        cache_file = os.path.join(cache_dir, 'opendota_heroes.json')
        if not os.path.exists(cache_file):
            return {}
        
        with open(cache_file, 'r', encoding='utf-8') as f:
            return json.load(f)
