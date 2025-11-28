# ==================== storage/task_queue.py ====================

import heapq
from typing import Optional, List
from dataclasses import dataclass, field
import threading

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import CrawlTask

class PriorityTaskQueue:
    """
    优先级任务队列

    按 priority 降序排列（priority 越高越先执行）
    """

    def __init__(self):
        self._heap: List[tuple] = []
        self._counter = 0
        self._lock = threading.Lock()

    def push(self, task: CrawlTask):
        """添加任务"""
        with self._lock:
            # 使用负数实现降序（heapq 是最小堆）
            heapq.heappush(
                self._heap,
                (-task.priority, self._counter, task)
            )
            self._counter += 1

    def pop(self) -> Optional[CrawlTask]:
        """取出最高优先级任务"""
        with self._lock:
            if self._heap:
                _, _, task = heapq.heappop(self._heap)
                return task
            return None

    def push_batch(self, tasks: List[CrawlTask]):
        """批量添加任务"""
        for task in tasks:
            self.push(task)

    def is_empty(self) -> bool:
        """检查是否为空"""
        with self._lock:
            return len(self._heap) == 0

    def size(self) -> int:
        """获取队列大小"""
        with self._lock:
            return len(self._heap)

    def clear(self):
        """清空队列"""
        with self._lock:
            self._heap.clear()