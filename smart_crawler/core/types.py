# ==================== core/types.py ====================

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum
from datetime import datetime

class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"

@dataclass
class CrawlConfig:
    """爬取配置"""
    goal: str                           # 用户需求描述
    root_url: str                       # 起始 URL
    max_depth: int = 5                  # 最大爬取深度
    max_branches: int = 3               # 每层最多展开的分支数
    max_pages: int = 100                # 最多爬取的页面总数
    max_concurrent: int = 5             # 最大并发数
    timeout_per_page: int = 30          # 单页超时时间（秒）
    total_timeout: int = 600            # 任务总超时时间（秒）
    same_domain_only: bool = True       # 是否限制同域名
    render_js: bool = False             # 是否渲染 JavaScript
    respect_robots_txt: bool = True     # 是否遵守 robots.txt
    request_delay: int = 1000           # 请求间隔（毫秒）
    output_schema: Optional[dict] = None  # 期望的输出数据结构

@dataclass
class CrawlTask:
    """爬取任务"""
    url: str
    depth: int
    parent_url: Optional[str] = None
    priority: float = 0.5               # 0-1, 越高越优先
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Link:
    """页面中的链接"""
    url: str
    anchor_text: str                    # 链接文字
    context: str                        # 链接周围的文字

@dataclass
class CleanedPage:
    """清洗后的页面"""
    url: str
    title: str
    text_content: str                   # 纯文本内容
    links: List[Link]                   # 结构化的链接列表
    raw_html: str                       # 原始 HTML 备用

@dataclass
class ScoredURL:
    """带评分的 URL"""
    url: str
    score: float                        # 0-1, 找到目标的可能性
    reason: str                         # 选择理由

@dataclass
class ExtractionResult:
    """提取结果"""
    found: bool
    data: List[dict]
    confidence: float

@dataclass
class PruneDecision:
    """剪枝决策"""
    should_prune: bool
    confidence: float
    reason: str

@dataclass
class FormattedResult:
    """格式化后的结果"""
    data: List[dict]
    summary: str
    quality_score: float
    warnings: List[str]

@dataclass
class CrawlProgress:
    """爬取进度"""
    pages_crawled: int = 0
    pages_queued: int = 0
    pages_pruned: int = 0
    current_depth: int = 0
    items_found: int = 0
    current_url: Optional[str] = None

@dataclass
class CrawlResult:
    """爬取最终结果"""
    task_id: str
    status: TaskStatus
    goal: str
    data: List[dict]
    summary: str
    quality_score: float
    statistics: Dict[str, int]
    trace: List[dict]
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None