#!/usr/bin/env python3
# ==================== server.py ====================
"""
Smart Crawler 服务器启动入口
"""

import logging
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.config import config
from core.types import CrawlConfig
from network.socket_server import CrawlerSocketServer
from network.protocol import MessageType, Message
from orchestrator import Orchestrator
from llm.glm_client import GLMClient
from agents.intent_recognizer import IntentRecognizerAgent

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level),
    format=config.log_format
)

logger = logging.getLogger(__name__)

# Global orchestrator instance
orchestrator = Orchestrator(glm_api_key=config.glm_api_key)

# Global intent recognizer agent
intent_recognizer = None
if config.glm_api_key:
    llm_client = GLMClient(api_key=config.glm_api_key)
    intent_recognizer = IntentRecognizerAgent(llm_client)

def create_server():
    """创建并配置服务器"""
    server = CrawlerSocketServer(
        host=config.socket_host,
        port=config.socket_port
    )

    # Register message handlers
    server.register_handler(MessageType.INTENT_ANALYZE, handle_intent_analyze)
    server.register_handler(MessageType.TASK_CREATE, handle_task_create)
    server.register_handler(MessageType.TASK_QUERY, handle_task_query)
    server.register_handler(MessageType.TASK_CANCEL, handle_task_cancel)
    server.register_handler(MessageType.TASK_RESULT, handle_task_result)
    server.register_handler(MessageType.HEARTBEAT, handle_heartbeat)

    return server

def handle_intent_analyze(payload: dict, connection) -> Message:
    """处理意图分析请求"""
    user_prompt = payload.get('prompt')
    target_url = payload.get('target_url')
    logger.info(f"Intent analyze request: {user_prompt}")

    # 如果没有配置 GLM API Key，返回简单的响应
    if not intent_recognizer:
        logger.warning("GLM API Key not configured, returning placeholder response")
        return Message(
            msg_type=MessageType.INTENT_RESULT,
            payload={
                "_request_id": payload.get("_request_id"),
                "original_prompt": user_prompt,
                "intent_type": "general_data",
                "confidence": 0.5,
                "entities": [],
                "ambiguities": ["需要配置 GLM API Key 以进行智能意图识别"],
                "enhanced_prompts": [
                    {
                        "prompt": user_prompt,
                        "description": "原始请求（未经过智能分析）",
                        "specificity_score": 0.5,
                        "inferred_schema": None,
                        "tags": ["原始"]
                    }
                ],
                "analysis": "系统未配置 GLM API Key，无法进行智能意图识别。将使用原始输入作为任务描述。"
            }
        )

    try:
        # 使用意图识别 Agent 分析
        result = intent_recognizer.recognize(
            user_prompt=user_prompt,
            target_url=target_url
        )

        # 转换为字典格式
        response_data = {
            "_request_id": payload.get("_request_id"),
            "original_prompt": result.original_prompt,
            "intent_type": result.intent_type.value,
            "confidence": result.confidence,
            "entities": [
                {
                    "entity_type": e.entity_type,
                    "value": e.value,
                    "confidence": e.confidence
                }
                for e in result.entities
            ],
            "ambiguities": result.ambiguities,
            "enhanced_prompts": [
                {
                    "prompt": p.prompt,
                    "description": p.description,
                    "specificity_score": p.specificity_score,
                    "inferred_schema": p.inferred_schema,
                    "tags": p.tags
                }
                for p in result.enhanced_prompts
            ],
            "analysis": result.analysis
        }

        logger.info(f"Intent analysis completed: {result.intent_type.value}, found {len(result.enhanced_prompts)} candidates")

        return Message(
            msg_type=MessageType.INTENT_RESULT,
            payload=response_data
        )

    except Exception as e:
        logger.error(f"Error analyzing intent: {e}")
        return Message(
            msg_type=MessageType.ERROR,
            payload={
                "_request_id": payload.get("_request_id"),
                "error": f"意图分析失败: {str(e)}"
            }
        )

def handle_task_create(payload: dict, connection) -> Message:
    """处理任务创建请求"""
    try:
        # Create crawl config
        config_data = payload.get("config", {})
        crawl_config = CrawlConfig(
            goal=payload.get("goal"),
            root_url=payload.get("root_url"),
            max_depth=config_data.get("max_depth", 5),
            max_branches=config_data.get("max_branches", 3),
            max_pages=config_data.get("max_pages", 100),
            output_schema=payload.get("output_schema")
        )

        # Create task using orchestrator
        task_id = orchestrator.create_task(crawl_config)

        # Subscribe connection to this task
        connection.subscribed_tasks.add(task_id)

        return Message(
            msg_type=MessageType.TASK_CREATED,
            payload={
                "_request_id": payload.get("_request_id"),
                "task_id": task_id,
                "status": "pending",
                "message": "任务已创建"
            }
        )
    except Exception as e:
        logger.error(f"Error creating task: {e}")
        return Message(
            msg_type=MessageType.ERROR,
            payload={
                "_request_id": payload.get("_request_id"),
                "error": str(e)
            }
        )

def handle_task_query(payload: dict, connection) -> Message:
    """处理任务查询请求"""
    task_id = payload.get("task_id")
    logger.info(f"Task query: {task_id}")

    status = orchestrator.get_task_status(task_id)
    if not status:
        return Message(
            msg_type=MessageType.ERROR,
            payload={
                "_request_id": payload.get("_request_id"),
                "error": "Task not found"
            }
        )

    return Message(
        msg_type=MessageType.TASK_STATUS,
        payload={
            "_request_id": payload.get("_request_id"),
            **status
        }
    )

def handle_task_cancel(payload: dict, connection) -> Message:
    """处理任务取消请求"""
    task_id = payload.get("task_id")
    logger.info(f"Task cancel: {task_id}")

    success = orchestrator.cancel_task(task_id)

    return Message(
        msg_type=MessageType.TASK_STATUS,
        payload={
            "_request_id": payload.get("_request_id"),
            "task_id": task_id,
            "success": success,
            "message": "任务已取消" if success else "任务未找到"
        }
    )

def handle_task_result(payload: dict, connection) -> Message:
    """处理任务结果请求"""
    task_id = payload.get("task_id")
    logger.info(f"Task result: {task_id}")

    results = orchestrator.get_task_results(task_id)
    if results is None:
        return Message(
            msg_type=MessageType.ERROR,
            payload={
                "_request_id": payload.get("_request_id"),
                "error": "Task not found"
            }
        )

    return Message(
        msg_type=MessageType.TASK_STATUS,
        payload={
            "_request_id": payload.get("_request_id"),
            "task_id": task_id,
            "results": results,
            "total": len(results)
        }
    )

def handle_heartbeat(payload: dict, connection) -> Message:
    """处理心跳请求"""
    return Message(
        msg_type=MessageType.HEARTBEAT,
        payload={
            "_request_id": payload.get("_request_id"),
            "status": "ok",
            "timestamp": payload.get("timestamp")
        }
    )

def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("Smart Crawler Server Starting...")
    logger.info("=" * 60)
    logger.info(f"Socket Server: {config.socket_host}:{config.socket_port}")
    logger.info(f"GLM API Key: {'Set' if config.glm_api_key else 'Not Set'}")
    logger.info("=" * 60)

    # Create and start server
    server = create_server()

    try:
        server.start()
        logger.info("Server started successfully!")
        logger.info("Press Ctrl+C to stop...")

        # Keep the main thread alive
        import time
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\nShutting down...")
        server.stop()
        logger.info("Server stopped.")

if __name__ == "__main__":
    main()