# ==================== orchestrator.py ====================
"""
Orchestrator - 核心调度引擎

职责：
1. 管理爬取任务生命周期
2. 协调各个 Agent 的工作
3. 控制爬取流程
4. 管理状态和结果
"""

import logging
import threading
import time
from typing import Optional, Dict, List
from datetime import datetime
import uuid

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.types import (
    CrawlConfig, CrawlTask, CrawlResult, CrawlProgress,
    TaskStatus, CleanedPage
)
from core.exceptions import TaskError, TimeoutError
from storage.state_manager import StateManager
from storage.task_queue import PriorityTaskQueue
from storage.result_store import ResultStore
from network.socket_fetcher import SocketHttpFetcher
from preprocessors.html_cleaner import HTMLPreprocessor
from llm.glm_client import GLMClient
from agents.navigator import NavigatorAgent
from agents.extractor import ExtractorAgent
from agents.pruner import PrunerAgent
from agents.formatter import FormatterAgent

logger = logging.getLogger(__name__)

class Orchestrator:
    """
    核心调度器

    管理整个爬取流程的执行
    """

    def __init__(self, glm_api_key: Optional[str] = None):
        self.tasks: Dict[str, 'TaskContext'] = {}
        self.fetcher = SocketHttpFetcher()
        self.preprocessor = HTMLPreprocessor()

        # Initialize LLM client and agents if API key is provided
        self.llm_client = None
        self.navigator_agent = None
        self.extractor_agent = None
        self.pruner_agent = None
        self.formatter_agent = None

        if glm_api_key:
            self.llm_client = GLMClient(api_key=glm_api_key)
            self.navigator_agent = NavigatorAgent(self.llm_client)
            self.extractor_agent = ExtractorAgent(self.llm_client)
            self.pruner_agent = PrunerAgent(self.llm_client)
            self.formatter_agent = FormatterAgent(self.llm_client)

        self._lock = threading.Lock()

    def create_task(self, config: CrawlConfig) -> str:
        """创建爬取任务"""
        task_id = f"task_{uuid.uuid4().hex[:12]}"

        context = TaskContext(
            task_id=task_id,
            config=config,
            state_manager=StateManager(),
            task_queue=PriorityTaskQueue(),
            result_store=ResultStore()
        )

        with self._lock:
            self.tasks[task_id] = context

        # Add initial task to queue
        initial_task = CrawlTask(
            url=config.root_url,
            depth=0,
            parent_url=None,
            priority=1.0
        )
        context.task_queue.push(initial_task)
        context.status = TaskStatus.PENDING

        logger.info(f"Task created: {task_id}")

        # Start task execution in background
        thread = threading.Thread(
            target=self._execute_task,
            args=(task_id,),
            daemon=True
        )
        thread.start()

        return task_id

    def get_task_status(self, task_id: str) -> Optional[dict]:
        """获取任务状态"""
        with self._lock:
            context = self.tasks.get(task_id)
            if not context:
                return None

            return {
                "task_id": task_id,
                "status": context.status.value,
                "progress": context.get_progress(),
                "created_at": context.created_at.isoformat()
            }

    def get_task_results(self, task_id: str) -> Optional[List[dict]]:
        """获取任务结果"""
        with self._lock:
            context = self.tasks.get(task_id)
            if not context:
                return None

            return context.result_store.get_all_with_metadata()

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        with self._lock:
            context = self.tasks.get(task_id)
            if not context:
                return False

            context.status = TaskStatus.CANCELLED
            logger.info(f"Task cancelled: {task_id}")
            return True

    def _execute_task(self, task_id: str):
        """执行爬取任务（后台线程）"""
        try:
            with self._lock:
                context = self.tasks.get(task_id)
                if not context:
                    return
                context.status = TaskStatus.RUNNING

            logger.info(f"Starting task execution: {task_id}")

            start_time = time.time()
            max_pages = context.config.max_pages
            max_depth = context.config.max_depth

            while not context.task_queue.is_empty():
                # Check timeout
                if time.time() - start_time > context.config.total_timeout:
                    logger.warning(f"Task timeout: {task_id}")
                    context.status = TaskStatus.TIMEOUT
                    break

                # Check cancellation
                if context.status == TaskStatus.CANCELLED:
                    break

                # Check max pages
                stats = context.state_manager.get_stats()
                if stats.total_visited >= max_pages:
                    logger.info(f"Reached max pages: {task_id}")
                    break

                # Get next task
                crawl_task = context.task_queue.pop()
                if not crawl_task:
                    break

                # Check depth
                if crawl_task.depth > max_depth:
                    continue

                # Check if URL can be visited
                if not context.state_manager.can_visit(crawl_task.url):
                    continue

                # Mark as in progress
                context.state_manager.mark_in_progress(crawl_task.url)

                try:
                    # Fetch page
                    logger.info(f"Fetching: {crawl_task.url}")
                    fetch_result = self.fetcher.fetch(crawl_task.url)

                    if fetch_result.error or fetch_result.status_code != 200:
                        context.state_manager.mark_failed(
                            crawl_task.url,
                            fetch_result.error or f"Status {fetch_result.status_code}"
                        )
                        continue

                    # Process HTML
                    cleaned_page = self.preprocessor.process(
                        fetch_result.body,
                        crawl_task.url
                    )

                    # Extract data if agents are available
                    if self.extractor_agent:
                        extraction_result = self.extractor_agent.run(
                            cleaned_page,
                            context.config.goal,
                            context.config.output_schema
                        )

                        if extraction_result.found and extraction_result.data:
                            context.result_store.add_batch(
                                extraction_result.data,
                                crawl_task.url
                            )
                            logger.info(f"Found {len(extraction_result.data)} items at {crawl_task.url}")

                    # Navigate to next pages if agents are available
                    if self.navigator_agent and crawl_task.depth < max_depth:
                        scored_urls = self.navigator_agent.run(
                            cleaned_page,
                            context.config.goal,
                            context.config.max_branches
                        )

                        # Add new tasks to queue
                        for scored_url in scored_urls:
                            new_task = CrawlTask(
                                url=scored_url.url,
                                depth=crawl_task.depth + 1,
                                parent_url=crawl_task.url,
                                priority=scored_url.score
                            )
                            context.task_queue.push(new_task)

                    # Mark as visited
                    context.state_manager.mark_visited(crawl_task.url)

                    # Delay between requests
                    time.sleep(context.config.request_delay / 1000.0)

                except Exception as e:
                    logger.error(f"Error processing {crawl_task.url}: {e}")
                    context.state_manager.mark_failed(crawl_task.url, str(e))

            # Task completed
            context.status = TaskStatus.COMPLETED
            context.completed_at = datetime.now()
            logger.info(f"Task completed: {task_id}, found {context.result_store.count()} items")

        except Exception as e:
            logger.error(f"Task execution error: {e}")
            with self._lock:
                context = self.tasks.get(task_id)
                if context:
                    context.status = TaskStatus.FAILED
                    context.error = str(e)


class TaskContext:
    """任务上下文"""

    def __init__(
        self,
        task_id: str,
        config: CrawlConfig,
        state_manager: StateManager,
        task_queue: PriorityTaskQueue,
        result_store: ResultStore
    ):
        self.task_id = task_id
        self.config = config
        self.state_manager = state_manager
        self.task_queue = task_queue
        self.result_store = result_store

        self.status = TaskStatus.PENDING
        self.created_at = datetime.now()
        self.completed_at: Optional[datetime] = None
        self.error: Optional[str] = None

    def get_progress(self) -> dict:
        """获取进度信息"""
        stats = self.state_manager.get_stats()
        return {
            "pages_crawled": stats.total_visited,
            "pages_queued": self.task_queue.size(),
            "pages_failed": stats.total_failed,
            "items_found": self.result_store.count()
        }