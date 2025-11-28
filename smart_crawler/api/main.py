# ==================== api/main.py ====================
"""
FastAPI 主应用
提供 RESTful API 和 WebSocket 接口
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
from typing import Dict, Set
import asyncio
import json

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.routes import intent, tasks, config as config_routes
from core.config import config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format=config.log_format
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="Smart Crawler API",
    description="基于 LLM 的智能网页爬虫系统 RESTful API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 中间件配置（允许前端跨域访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket 连接管理
class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        # task_id -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, task_id: str):
        """连接 WebSocket"""
        await websocket.accept()
        async with self._lock:
            if task_id not in self.active_connections:
                self.active_connections[task_id] = set()
            self.active_connections[task_id].add(websocket)
        logger.info(f"WebSocket connected for task: {task_id}")

    async def disconnect(self, websocket: WebSocket, task_id: str):
        """断开 WebSocket"""
        async with self._lock:
            if task_id in self.active_connections:
                self.active_connections[task_id].discard(websocket)
                if not self.active_connections[task_id]:
                    del self.active_connections[task_id]
        logger.info(f"WebSocket disconnected for task: {task_id}")

    async def send_message(self, task_id: str, message: dict):
        """向订阅了特定任务的所有客户端发送消息"""
        async with self._lock:
            connections = self.active_connections.get(task_id, set()).copy()

        if connections:
            disconnected = []
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send message: {e}")
                    disconnected.append(connection)

            # 清理断开的连接
            if disconnected:
                async with self._lock:
                    if task_id in self.active_connections:
                        for conn in disconnected:
                            self.active_connections[task_id].discard(conn)

    async def broadcast(self, message: dict):
        """广播消息到所有连接"""
        async with self._lock:
            all_connections = []
            for connections in self.active_connections.values():
                all_connections.extend(connections)

        for connection in all_connections:
            try:
                await connection.send_json(message)
            except:
                pass

# 全局 WebSocket 管理器
ws_manager = ConnectionManager()

# 注册路由
app.include_router(intent.router, prefix="/api/v1")
app.include_router(tasks.router, prefix="/api/v1")
app.include_router(config_routes.router, prefix="/api/v1")

# 根路径
@app.get("/", tags=["根路径"])
async def root():
    """API 根路径"""
    return {
        "name": "Smart Crawler API",
        "version": "1.0.0",
        "description": "基于 LLM 的智能网页爬虫系统",
        "docs": "/docs",
        "endpoints": {
            "intent": "/api/v1/intent",
            "tasks": "/api/v1/tasks",
            "config": "/api/v1/config",
            "websocket": "/ws"
        }
    }

# WebSocket 端点
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket 连接端点

    客户端连接后需要发送订阅消息：
    {
        "action": "subscribe",
        "task_id": "task_xxx"
    }

    服务器会推送以下事件：
    - task.progress: 任务进度更新
    - task.item_found: 发现新数据
    - task.completed: 任务完成
    - task.failed: 任务失败
    """
    await websocket.accept()
    task_id = None

    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            message = json.loads(data)

            action = message.get("action")

            if action == "subscribe":
                # 订阅任务
                new_task_id = message.get("task_id")
                if not new_task_id:
                    await websocket.send_json({
                        "event": "error",
                        "message": "缺少 task_id 参数"
                    })
                    continue

                # 如果已经订阅了其他任务，先取消订阅
                if task_id:
                    await ws_manager.disconnect(websocket, task_id)

                # 订阅新任务
                task_id = new_task_id
                await ws_manager.connect(websocket, task_id)

                await websocket.send_json({
                    "event": "subscribed",
                    "task_id": task_id,
                    "message": f"已订阅任务 {task_id}"
                })

            elif action == "unsubscribe":
                # 取消订阅
                if task_id:
                    await ws_manager.disconnect(websocket, task_id)
                    await websocket.send_json({
                        "event": "unsubscribed",
                        "task_id": task_id,
                        "message": f"已取消订阅任务 {task_id}"
                    })
                    task_id = None

            elif action == "ping":
                # 心跳
                await websocket.send_json({
                    "event": "pong",
                    "timestamp": message.get("timestamp")
                })

            else:
                await websocket.send_json({
                    "event": "error",
                    "message": f"未知操作: {action}"
                })

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected")
        if task_id:
            await ws_manager.disconnect(websocket, task_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if task_id:
            await ws_manager.disconnect(websocket, task_id)

# 异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP 异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.detail if isinstance(exc.detail, dict) else {"error": {"message": str(exc.detail)}}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """通用异常处理"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "服务器内部错误",
                "detail": str(exc) if config.log_level == "DEBUG" else None
            }
        }
    )

# 启动和关闭事件
@app.on_event("startup")
async def startup_event():
    """应用启动时执行"""
    logger.info("=" * 60)
    logger.info("Smart Crawler API Starting...")
    logger.info("=" * 60)
    logger.info(f"API Server: {config.api_host}:{config.api_port}")
    logger.info(f"Documentation: http://{config.api_host}:{config.api_port}/docs")
    logger.info(f"GLM API: {'Configured' if config.glm_api_key else 'Not Configured'}")
    logger.info("=" * 60)

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时执行"""
    logger.info("Smart Crawler API Shutting down...")

# 用于程序化访问 WebSocket 管理器的辅助函数
def get_ws_manager():
    """获取 WebSocket 管理器（供其他模块使用）"""
    return ws_manager

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=config.api_host,
        port=config.api_port,
        reload=True,
        log_level=config.log_level.lower()
    )