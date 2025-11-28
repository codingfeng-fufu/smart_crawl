# ==================== api/schemas.py ====================
"""
Pydantic 数据模型定义
用于 API 请求和响应的验证
"""

from pydantic import BaseModel, Field, validator
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum

# ==================== 基础类型 ====================

class TaskStatusEnum(str, Enum):
    """任务状态枚举"""
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    timeout = "timeout"

class IntentTypeEnum(str, Enum):
    """意图类型枚举"""
    contact_info = "contact_info"
    personnel_list = "personnel_list"
    article_content = "article_content"
    document_file = "document_file"
    event_info = "event_info"
    product_info = "product_info"
    general_data = "general_data"
    unknown = "unknown"

# ==================== 意图识别相关 ====================

class IntentAnalyzeRequest(BaseModel):
    """意图分析请求"""
    prompt: str = Field(..., description="用户输入的需求描述", min_length=1)
    target_url: Optional[str] = Field(None, description="目标网站 URL")
    context: Optional[str] = Field(None, description="额外上下文信息")

    class Config:
        schema_extra = {
            "example": {
                "prompt": "找一下信息学院老师的联系方式",
                "target_url": "https://www.example-university.edu.cn"
            }
        }

class ExtractedEntitySchema(BaseModel):
    """提取的实体"""
    entity_type: str = Field(..., description="实体类型")
    value: str = Field(..., description="实体值")
    confidence: float = Field(..., description="置信度", ge=0.0, le=1.0)

class EnhancedPromptSchema(BaseModel):
    """增强后的提示词"""
    prompt: str = Field(..., description="增强后的任务描述")
    description: str = Field(..., description="描述说明")
    specificity_score: float = Field(..., description="具体化程度评分", ge=0.0, le=1.0)
    inferred_schema: Optional[Dict[str, Any]] = Field(None, description="推断的输出数据结构")
    tags: List[str] = Field(default_factory=list, description="标签列表")

class IntentAnalyzeResponse(BaseModel):
    """意图分析响应"""
    original_prompt: str = Field(..., description="原始输入")
    intent_type: IntentTypeEnum = Field(..., description="意图类型")
    confidence: float = Field(..., description="置信度", ge=0.0, le=1.0)
    entities: List[ExtractedEntitySchema] = Field(default_factory=list, description="提取的实体")
    ambiguities: List[str] = Field(default_factory=list, description="歧义列表")
    enhanced_prompts: List[EnhancedPromptSchema] = Field(..., description="候选任务列表")
    analysis: str = Field(..., description="分析说明")

# ==================== 任务管理相关 ====================

class CrawlConfigSchema(BaseModel):
    """爬取配置"""
    max_depth: int = Field(5, description="最大爬取深度", ge=1, le=10)
    max_branches: int = Field(3, description="每层最多展开的分支数", ge=1, le=10)
    max_pages: int = Field(100, description="最多爬取的页面总数", ge=1, le=1000)
    max_concurrent: int = Field(5, description="最大并发数", ge=1, le=20)
    timeout_per_page: int = Field(30, description="单页超时时间（秒）", ge=5, le=300)
    total_timeout: int = Field(600, description="任务总超时时间（秒）", ge=60, le=3600)
    same_domain_only: bool = Field(True, description="是否限制同域名")
    request_delay: int = Field(1000, description="请求间隔（毫秒）", ge=0, le=10000)
    output_schema: Optional[Dict[str, Any]] = Field(None, description="期望的输出数据结构")

class TaskCreateRequest(BaseModel):
    """创建任务请求"""
    goal: str = Field(..., description="爬取目标描述", min_length=1)
    root_url: str = Field(..., description="起始 URL", min_length=1)
    config: Optional[CrawlConfigSchema] = Field(None, description="爬取配置")

    @validator('root_url')
    def validate_url(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL 必须以 http:// 或 https:// 开头')
        return v

    class Config:
        schema_extra = {
            "example": {
                "goal": "获取信息学院全体教师的姓名、职称、邮箱",
                "root_url": "https://www.example-university.edu.cn",
                "config": {
                    "max_depth": 4,
                    "max_branches": 5,
                    "max_pages": 100
                }
            }
        }

class TaskCreateResponse(BaseModel):
    """创建任务响应"""
    task_id: str = Field(..., description="任务 ID")
    status: TaskStatusEnum = Field(..., description="任务状态")
    created_at: datetime = Field(..., description="创建时间")
    message: str = Field("任务已创建", description="响应消息")

class ProgressSchema(BaseModel):
    """任务进度"""
    pages_crawled: int = Field(0, description="已爬取页面数")
    pages_queued: int = Field(0, description="队列中的页面数")
    pages_failed: int = Field(0, description="失败的页面数")
    items_found: int = Field(0, description="已找到的数据条数")
    current_url: Optional[str] = Field(None, description="当前正在爬取的 URL")

class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    task_id: str = Field(..., description="任务 ID")
    status: TaskStatusEnum = Field(..., description="任务状态")
    goal: Optional[str] = Field(None, description="任务目标")
    progress: Optional[ProgressSchema] = Field(None, description="任务进度")
    created_at: datetime = Field(..., description="创建时间")
    started_at: Optional[datetime] = Field(None, description="开始时间")
    completed_at: Optional[datetime] = Field(None, description="完成时间")
    error: Optional[str] = Field(None, description="错误信息")

class TaskListResponse(BaseModel):
    """任务列表响应"""
    tasks: List[TaskStatusResponse] = Field(..., description="任务列表")
    total: int = Field(..., description="总数")
    offset: int = Field(0, description="偏移量")
    limit: int = Field(20, description="每页数量")

# ==================== 结果查询相关 ====================

class TaskResultItem(BaseModel):
    """单条结果数据"""
    data: Dict[str, Any] = Field(..., description="数据内容")
    metadata: Optional[Dict[str, Any]] = Field(None, description="元数据")

class TaskResultResponse(BaseModel):
    """任务结果响应"""
    task_id: str = Field(..., description="任务 ID")
    total: int = Field(..., description="总数据条数")
    data: List[Dict[str, Any]] = Field(..., description="数据列表")
    format: str = Field("json", description="数据格式")

class ExportRequest(BaseModel):
    """导出请求"""
    format: str = Field("json", description="导出格式: json, csv, xlsx")
    include_metadata: bool = Field(True, description="是否包含元数据")

    @validator('format')
    def validate_format(cls, v):
        if v not in ['json', 'csv', 'xlsx']:
            raise ValueError('format 必须是 json, csv 或 xlsx')
        return v

# ==================== 配置相关 ====================

class ConfigDefaultsResponse(BaseModel):
    """默认配置响应"""
    crawl_config: CrawlConfigSchema = Field(..., description="默认爬取配置")

class URLValidateRequest(BaseModel):
    """URL 验证请求"""
    url: str = Field(..., description="待验证的 URL")

class URLValidateResponse(BaseModel):
    """URL 验证响应"""
    valid: bool = Field(..., description="是否有效")
    message: str = Field(..., description="验证消息")
    normalized_url: Optional[str] = Field(None, description="规范化后的 URL")

# ==================== 系统状态相关 ====================

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field("ok", description="服务状态")
    timestamp: datetime = Field(..., description="当前时间")
    version: str = Field("1.0.0", description="版本号")
    services: Dict[str, str] = Field(..., description="各服务状态")

class UsageStatistics(BaseModel):
    """使用统计"""
    total_tasks: int = Field(0, description="总任务数")
    running_tasks: int = Field(0, description="运行中的任务数")
    completed_tasks: int = Field(0, description="已完成的任务数")
    failed_tasks: int = Field(0, description="失败的任务数")
    total_pages_crawled: int = Field(0, description="总爬取页面数")
    total_items_found: int = Field(0, description="总数据条数")

# ==================== WebSocket 相关 ====================

class WSSubscribeMessage(BaseModel):
    """WebSocket 订阅消息"""
    action: str = Field("subscribe", description="操作类型")
    task_id: str = Field(..., description="任务 ID")

class WSProgressMessage(BaseModel):
    """WebSocket 进度消息"""
    event: str = Field("task.progress", description="事件类型")
    task_id: str = Field(..., description="任务 ID")
    data: ProgressSchema = Field(..., description="进度数据")

class WSItemFoundMessage(BaseModel):
    """WebSocket 数据发现消息"""
    event: str = Field("task.item_found", description="事件类型")
    task_id: str = Field(..., description="任务 ID")
    data: Dict[str, Any] = Field(..., description="发现的数据")

class WSCompletedMessage(BaseModel):
    """WebSocket 完成消息"""
    event: str = Field("task.completed", description="事件类型")
    task_id: str = Field(..., description="任务 ID")
    data: Dict[str, Any] = Field(..., description="完成数据")

# ==================== 错误响应 ====================

class ErrorDetail(BaseModel):
    """错误详情"""
    field: str = Field(..., description="错误字段")
    message: str = Field(..., description="错误消息")

class ErrorResponse(BaseModel):
    """错误响应"""
    error: Dict[str, Any] = Field(..., description="错误信息")

    class Config:
        schema_extra = {
            "example": {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "请求参数验证失败",
                    "details": [
                        {"field": "root_url", "message": "必须是有效的 URL 格式"}
                    ]
                }
            }
        }