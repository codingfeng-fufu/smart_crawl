# ==================== storage/result_store.py ====================

from typing import List, Optional
from dataclasses import dataclass
import threading
import json

@dataclass
class StoredItem:
    """存储的数据项"""
    data: dict
    source_url: str
    extracted_at: str

class ResultStore:
    """
    结果存储

    职责：存储和聚合爬取结果
    """

    def __init__(self):
        self._items: List[StoredItem] = []
        self._lock = threading.Lock()

    def add(self, data: dict, source_url: str):
        """添加数据"""
        from datetime import datetime

        with self._lock:
            self._items.append(StoredItem(
                data=data,
                source_url=source_url,
                extracted_at=datetime.now().isoformat()
            ))

    def add_batch(self, items: List[dict], source_url: str):
        """批量添加"""
        for item in items:
            self.add(item, source_url)

    def get_all(self) -> List[dict]:
        """获取所有数据"""
        with self._lock:
            return [item.data for item in self._items]

    def get_all_with_metadata(self) -> List[dict]:
        """获取所有数据（含元数据）"""
        with self._lock:
            return [
                {
                    **item.data,
                    "_metadata": {
                        "source_url": item.source_url,
                        "extracted_at": item.extracted_at
                    }
                }
                for item in self._items
            ]

    def count(self) -> int:
        """获取数据条数"""
        with self._lock:
            return len(self._items)

    def is_goal_satisfied(self, min_count: int = 1) -> bool:
        """检查是否满足目标"""
        return self.count() >= min_count

    def export_json(self) -> str:
        """导出为 JSON"""
        return json.dumps(
            self.get_all_with_metadata(),
            ensure_ascii=False,
            indent=2
        )

    def clear(self):
        """清空存储"""
        with self._lock:
            self._items.clear()