# ==================== api/routes/intent.py ====================
"""
意图识别相关 API 路由
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import logging

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.schemas import (
    IntentAnalyzeRequest,
    IntentAnalyzeResponse,
    ErrorResponse
)
from llm.glm_client import GLMClient
from agents.intent_recognizer import IntentRecognizerAgent
from core.config import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/intent", tags=["意图识别"])

# 全局 Intent Recognizer
_intent_recognizer: Optional[IntentRecognizerAgent] = None

def get_intent_recognizer() -> IntentRecognizerAgent:
    """获取意图识别 Agent（依赖注入）"""
    global _intent_recognizer

    if _intent_recognizer is None:
        if not config.glm_api_key:
            raise HTTPException(
                status_code=503,
                detail={
                    "error": {
                        "code": "GLM_API_KEY_NOT_CONFIGURED",
                        "message": "GLM API Key 未配置，无法使用意图识别功能",
                        "solution": "请在环境变量中设置 GLM_API_KEY"
                    }
                }
            )

        llm_client = GLMClient(api_key=config.glm_api_key, model=config.glm_model)
        _intent_recognizer = IntentRecognizerAgent(llm_client)

    return _intent_recognizer

@router.post(
    "/analyze",
    response_model=IntentAnalyzeResponse,
    summary="分析用户意图",
    description="分析用户的模糊输入，识别意图类型，生成多个具体化的候选任务"
)
async def analyze_intent(
    request: IntentAnalyzeRequest,
    agent: IntentRecognizerAgent = Depends(get_intent_recognizer)
):
    """
    意图分析接口

    - **prompt**: 用户输入的需求描述
    - **target_url**: 目标网站 URL（可选）
    - **context**: 额外上下文信息（可选）

    返回意图类型、实体、歧义、候选任务等信息
    """
    try:
        logger.info(f"Intent analyze request: {request.prompt}")

        # 调用意图识别 Agent
        result = agent.recognize(
            user_prompt=request.prompt,
            target_url=request.target_url,
            context=request.context
        )

        # 转换为响应格式
        response = IntentAnalyzeResponse(
            original_prompt=result.original_prompt,
            intent_type=result.intent_type.value,
            confidence=result.confidence,
            entities=[
                {
                    "entity_type": e.entity_type,
                    "value": e.value,
                    "confidence": e.confidence
                }
                for e in result.entities
            ],
            ambiguities=result.ambiguities,
            enhanced_prompts=[
                {
                    "prompt": p.prompt,
                    "description": p.description,
                    "specificity_score": p.specificity_score,
                    "inferred_schema": p.inferred_schema,
                    "tags": p.tags
                }
                for p in result.enhanced_prompts
            ],
            analysis=result.analysis
        )

        logger.info(f"Intent analysis completed: {result.intent_type.value}, "
                   f"{len(result.enhanced_prompts)} candidates")

        return response

    except Exception as e:
        logger.error(f"Intent analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "code": "INTENT_ANALYSIS_FAILED",
                    "message": f"意图分析失败: {str(e)}"
                }
            }
        )

@router.post(
    "/quick-enhance",
    response_model=IntentAnalyzeResponse,
    summary="快速增强 Prompt",
    description="快速生成增强后的候选任务，不进行完整的意图分析"
)
async def quick_enhance(
    request: IntentAnalyzeRequest,
    agent: IntentRecognizerAgent = Depends(get_intent_recognizer)
):
    """
    快速增强接口（与 analyze 相同，保留以兼容文档）
    """
    return await analyze_intent(request, agent)