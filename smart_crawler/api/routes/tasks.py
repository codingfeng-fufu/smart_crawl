# ==================== api/routes/tasks.py ====================
"""
任务管理相关 API 路由
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
import logging
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.schemas import (
    TaskCreateRequest,
    TaskCreateResponse,
    TaskStatusResponse,
    TaskListResponse,
    TaskResultResponse,
    ExportRequest,
    ProgressSchema,
    TaskStatusEnum
)
from core.types import CrawlConfig
from orchestrator import Orchestrator
from core.config import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/tasks", tags=["任务管理"])

# 全局 Orchestrator 实例
_orchestrator: Optional[Orchestrator] = None

def get_orchestrator() -> Orchestrator:
    """获取 Orchestrator 实例"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator(glm_api_key=config.glm_api_key)
    return _orchestrator

@router.post(
    "",
    response_model=TaskCreateResponse,
    status_code=201,
    summary="创建爬取任务",
    description="创建一个新的网页爬取任务"
)
async def create_task(request: TaskCreateRequest):
    """
    创建爬取任务

    - **goal**: 爬取目标描述
    - **root_url**: 起始 URL
    - **config**: 爬取配置（可选）

    返回任务 ID 和状态
    """
    try:
        logger.info(f"Create task request: {request.goal}")

        # 构建爬取配置
        config_data = request.config.dict() if request.config else {}
        crawl_config = CrawlConfig(
            goal=request.goal,
            root_url=request.root_url,
            max_depth=config_data.get('max_depth', 5),
            max_branches=config_data.get('max_branches', 3),
            max_pages=config_data.get('max_pages', 100),
            max_concurrent=config_data.get('max_concurrent', 5),
            timeout_per_page=config_data.get('timeout_per_page', 30),
            total_timeout=config_data.get('total_timeout', 600),
            same_domain_only=config_data.get('same_domain_only', True),
            request_delay=config_data.get('request_delay', 1000),
            output_schema=config_data.get('output_schema')
        )

        # 创建任务
        orchestrator = get_orchestrator()
        task_id = orchestrator.create_task(crawl_config)

        logger.info(f"Task created: {task_id}")

        return TaskCreateResponse(
            task_id=task_id,
            status=TaskStatusEnum.pending,
            created_at=datetime.now(),
            message="任务已创建"
        )

    except Exception as e:
        logger.error(f"Create task failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "TASK_CREATION_FAILED",
                    "message": f"任务创建失败: {str(e)}"
                }
            }
        )

@router.get(
    "/{task_id}",
    response_model=TaskStatusResponse,
    summary="查询任务状态",
    description="获取指定任务的当前状态和进度"
)
async def get_task_status(task_id: str):
    """
    查询任务状态

    - **task_id**: 任务 ID

    返回任务的详细状态信息
    """
    try:
        orchestrator = get_orchestrator()
        status = orchestrator.get_task_status(task_id)

        if not status:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "TASK_NOT_FOUND",
                        "message": f"任务 {task_id} 不存在"
                    }
                }
            )

        # 构建响应
        progress_data = status.get('progress', {})
        response = TaskStatusResponse(
            task_id=task_id,
            status=TaskStatusEnum(status['status']),
            goal=status.get('goal'),
            progress=ProgressSchema(
                pages_crawled=progress_data.get('pages_crawled', 0),
                pages_queued=progress_data.get('pages_queued', 0),
                pages_failed=progress_data.get('pages_failed', 0),
                items_found=progress_data.get('items_found', 0)
            ),
            created_at=datetime.fromisoformat(status['created_at'])
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get task status failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"查询任务状态失败: {str(e)}"
                }
            }
        )

@router.get(
    "",
    response_model=TaskListResponse,
    summary="获取任务列表",
    description="获取任务列表，支持状态筛选和分页"
)
async def list_tasks(
    status: Optional[TaskStatusEnum] = Query(None, description="任务状态筛选"),
    limit: int = Query(20, ge=1, le=100, description="每页数量"),
    offset: int = Query(0, ge=0, description="偏移量")
):
    """
    获取任务列表

    - **status**: 状态筛选（可选）
    - **limit**: 每页数量
    - **offset**: 偏移量

    返回任务列表
    """
    try:
        orchestrator = get_orchestrator()

        # 获取所有任务（简化实现，实际应该从 orchestrator 获取）
        all_tasks = []
        for task_id, context in orchestrator.tasks.items():
            task_status = context.status.value
            if status and task_status != status.value:
                continue

            progress_data = context.get_progress()
            task_info = TaskStatusResponse(
                task_id=task_id,
                status=TaskStatusEnum(task_status),
                goal=context.config.goal,
                progress=ProgressSchema(
                    pages_crawled=progress_data.get('pages_crawled', 0),
                    pages_queued=progress_data.get('pages_queued', 0),
                    pages_failed=progress_data.get('pages_failed', 0),
                    items_found=progress_data.get('items_found', 0)
                ),
                created_at=context.created_at,
                completed_at=context.completed_at,
                error=context.error
            )
            all_tasks.append(task_info)

        # 分页
        total = len(all_tasks)
        tasks = all_tasks[offset:offset + limit]

        return TaskListResponse(
            tasks=tasks,
            total=total,
            offset=offset,
            limit=limit
        )

    except Exception as e:
        logger.error(f"List tasks failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"获取任务列表失败: {str(e)}"
                }
            }
        )

@router.post(
    "/{task_id}/cancel",
    summary="取消任务",
    description="取消正在运行的任务"
)
async def cancel_task(task_id: str):
    """
    取消任务

    - **task_id**: 任务 ID

    返回取消结果
    """
    try:
        orchestrator = get_orchestrator()
        success = orchestrator.cancel_task(task_id)

        if not success:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "TASK_NOT_FOUND",
                        "message": f"任务 {task_id} 不存在"
                    }
                }
            )

        return {
            "success": True,
            "message": f"任务 {task_id} 已取消",
            "task_id": task_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cancel task failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"取消任务失败: {str(e)}"
                }
            }
        )

@router.get(
    "/{task_id}/results",
    response_model=TaskResultResponse,
    summary="获取任务结果",
    description="获取任务爬取的数据结果"
)
async def get_task_results(
    task_id: str,
    format: str = Query("json", description="返回格式: json"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制")
):
    """
    获取任务结果

    - **task_id**: 任务 ID
    - **format**: 返回格式
    - **limit**: 返回数量限制

    返回爬取到的数据
    """
    try:
        orchestrator = get_orchestrator()
        results = orchestrator.get_task_results(task_id)

        if results is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "TASK_NOT_FOUND",
                        "message": f"任务 {task_id} 不存在"
                    }
                }
            )

        # 限制返回数量
        limited_results = results[:limit]

        return TaskResultResponse(
            task_id=task_id,
            total=len(results),
            data=limited_results,
            format=format
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get task results failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"获取任务结果失败: {str(e)}"
                }
            }
        )

@router.post(
    "/{task_id}/results/export",
    summary="导出任务结果",
    description="将任务结果导出为指定格式"
)
async def export_task_results(task_id: str, request: ExportRequest):
    """
    导出任务结果

    - **task_id**: 任务 ID
    - **format**: 导出格式（json, csv, xlsx）
    - **include_metadata**: 是否包含元数据

    返回导出的文件或数据
    """
    try:
        orchestrator = get_orchestrator()
        results = orchestrator.get_task_results(task_id)

        if results is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "TASK_NOT_FOUND",
                        "message": f"任务 {task_id} 不存在"
                    }
                }
            )

        # 根据格式处理数据
        if request.format == 'json':
            import json
            data_str = json.dumps(results, ensure_ascii=False, indent=2)
            return {
                "format": "json",
                "data": data_str,
                "filename": f"task_{task_id}_results.json"
            }
        elif request.format == 'csv':
            # CSV 导出（简化实现）
            return {
                "format": "csv",
                "message": "CSV 导出功能待实现",
                "data": results
            }
        elif request.format == 'xlsx':
            # Excel 导出（简化实现）
            return {
                "format": "xlsx",
                "message": "Excel 导出功能待实现",
                "data": results
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export task results failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": f"导出任务结果失败: {str(e)}"
                }
            }
        )

@router.get(
    "/{task_id}/trace",
    summary="获取爬取路径",
    description="获取任务的爬取路径追踪信息"
)
async def get_task_trace(task_id: str):
    """
    获取爬取路径

    - **task_id**: 任务 ID

    返回爬取路径的详细信息
    """
    # 简化实现
    return {
        "task_id": task_id,
        "trace": [],
        "message": "爬取路径追踪功能待实现"
    }