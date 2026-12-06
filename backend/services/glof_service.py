"""
GLOF (Glacial Lake Outburst Flood) Sample Architecture Service
SIH26191 Future-Ready Module
"""

import os
import json
from typing import List, Dict, Any

class GlofService:
    def __init__(self):
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        self.glof_path = os.path.join(self.base_dir, "backend", "data", "glof_demo.json")
        self.lakes = self._load_lakes()

    def _load_lakes(self) -> List[Dict[str, Any]]:
        if os.path.exists(self.glof_path):
            with open(self.glof_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def get_all_lakes(self) -> List[Dict[str, Any]]:
        return self.lakes

    def get_lake_by_id(self, lake_id: str) -> Dict[str, Any]:
        for l in self.lakes:
            if l.get("glacial_lake_id") == lake_id:
                return l
        return None

glof_service = GlofService()
