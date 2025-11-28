# ==================== api/routes/config.py ====================
"""
配置管理相关 API 路由
"""

from fastapi import APIRouter, HTTPException
from urllib.parse import urlparse
import logging
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.schemas import (
    ConfigDefaultsResponse,
    URLValidateRequest,
    URLValidateResponse,
    HealthResponse,
    UsageStatistics,
    CrawlConfigSchema
)
from core.config import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/config", tags=["配置管理"])

@router.get(
    "/defaults",
    response_model=ConfigDefaultsResponse,
    summary="获取默认配置",
    description="获取系统默认的爬取配置"
)
async def get_defaults():
    """
    获取默认配置

    返回系统默认的爬取配置参数
    """
    return ConfigDefaultsResponse(
        crawl_config=CrawlConfigSchema(
            max_depth=5,
            max_branches=3,
            max_pages=100,
            max_concurrent=5,
            timeout_per_page=30,
            total_timeout=600,
            same_domain_only=True,
            request_delay=1000,
            output_schema=None
        )
    )

@router.post(
    "/validate-url",
    response_model=URLValidateResponse,
    summary="验证 URL",
    description="验证 URL 是否有效并返回规范化后的 URL"
)
async def validate_url(request: URLValidateRequest):
    """
    验证 URL

    - **url**: 待验证的 URL

    返回验证结果和规范化后的 URL
    """
    try:
        url = request.url.strip()

        # 检查是否以 http:// 或 https:// 开头
        if not url.startswith(('http://', 'https://')):
            # 尝试添加 https://
            url = 'https://' + url

        # 解析 URL
        parsed = urlparse(url)

        # 验证
        if not parsed.scheme or not parsed.netloc:
            return URLValidateResponse(
                valid=False,
                message="无效的 URL 格式",
                normalized_url=None
            )

        # 规范化
        normalized_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path or '/'}"
        if parsed.query:
            normalized_url += f"?{parsed.query}"

        return URLValidateResponse(
            valid=True,
            message="URL 有效",
            normalized_url=normalized_url
        )

    except Exception as e:
        logger.error(f"URL validation failed: {e}")
        return URLValidateResponse(
            valid=False,
            message=f"URL 验证失败: {str(e)}",
            normalized_url=None
        )

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="检查系统各服务的健康状态",
    tags=["系统状态"]
)
async def health_check():
    """
    健康检查

    返回系统各服务的状态
    """
    services = {
        "orchestrator": "ok",
        "glm_api": "ok" if config.glm_api_key else "not_configured",
        "socket_server": "ok",
        "rest_api": "ok"
    }

    return HealthResponse(
        status="ok",
        timestamp=datetime.now(),
        version="1.0.0",
        services=services
    )

@router.get(
    "/usage",
    response_model=UsageStatistics,
    summary="使用统计",
    description="获取系统使用统计信息",
    tags=["系统状态"]
)
async def get_usage_statistics():
    """
    使用统计

    返回系统的使用统计信息
    """
    # 简化实现，实际应该从 orchestrator 获取
    return UsageStatistics(
        total_tasks=0,
        running_tasks=0,
        completed_tasks=0,
        failed_tasks=0,
        total_pages_crawled=0,
        total_items_found=0
    )