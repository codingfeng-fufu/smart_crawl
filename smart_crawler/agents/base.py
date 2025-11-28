# ==================== agents/base.py ====================

from abc import ABC, abstractmethod
from typing import Any
from dataclasses import dataclass

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm.glm_client import LLMClient, ChatMessage

@dataclass
class AgentConfig:
    """Agent 配置"""
    temperature: float = 0.7
    max_tokens: int = 2000
    max_retries: int = 2

class BaseAgent(ABC):
    """
    智能体基类

    所有 Agent 继承此类，实现：
    - 系统提示词
    - 输入格式化
    - 输出解析
    """

    def __init__(self, llm_client: LLMClient, config: AgentConfig = None):
        self.llm = llm_client
        self.config = config or AgentConfig()

    @abstractmethod
    def get_system_prompt(self) -> str:
        """返回系统提示词"""
        pass

    @abstractmethod
    def format_input(self, *args, **kwargs) -> str:
        """格式化输入为用户消息"""
        pass

    @abstractmethod
    def parse_output(self, response: str) -> Any:
        """解析模型输出"""
        pass

    def run(self, *args, **kwargs) -> Any:
        """执行 Agent"""
        user_message = self.format_input(*args, **kwargs)

        messages = [
            ChatMessage(role="system", content=self.get_system_prompt()),
            ChatMessage(role="user", content=user_message)
        ]

        response = self.llm.chat(
            messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens
        )

        return self.parse_output(response.content)

    def run_json(self, *args, **kwargs) -> dict:
        """执行 Agent，返回 JSON"""
        user_message = self.format_input(*args, **kwargs)

        messages = [
            ChatMessage(role="system", content=self.get_system_prompt()),
            ChatMessage(role="user", content=user_message)
        ]

        return self.llm.chat_json(
            messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens
        )