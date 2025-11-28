# ==================== storage/state_manager.py ====================

from typing import Set, Dict, Optional
from dataclasses import dataclass, field
import threading

@dataclass
class CrawlStats:
    """爬取统计"""
    total_visited: int = 0
    total_in_progress: int = 0
    total_failed: int = 0

class StateManager:
    """
    状态管理器

    职责：维护爬取状态，线程安全
    """

    def __init__(self):
        self.visited: Set[str] = set()
        self.in_progress: Set[str] = set()
        self.failed: Dict[str, str] = {}
        self._lock = threading.Lock()

    def mark_in_progress(self, url: str) -> bool:
        """标记 URL 正在处理"""
        with self._lock:
            if url in self.visited or url in self.in_progress:
                return False
            self.in_progress.add(url)
            return True

    def mark_visited(self, url: str):
        """标记 URL 已访问"""
        with self._lock:
            self.in_progress.discard(url)
            self.visited.add(url)

    def mark_failed(self, url: str, error: str):
        """标记 URL 失败"""
        with self._lock:
            self.in_progress.discard(url)
            self.failed[url] = error

    def is_visited(self, url: str) -> bool:
        """检查是否已访问"""
        with self._lock:
            return url in self.visited

    def can_visit(self, url: str) -> bool:
        """检查是否可以访问"""
        with self._lock:
            return url not in self.visited and url not in self.in_progress

    def get_stats(self) -> CrawlStats:
        """获取统计信息"""
        with self._lock:
            return CrawlStats(
                total_visited=len(self.visited),
                total_in_progress=len(self.in_progress),
                total_failed=len(self.failed)
            )

    def reset(self):
        """重置状态"""
        with self._lock:
            self.visited.clear()
            self.in_progress.clear()
            self.failed.clear()