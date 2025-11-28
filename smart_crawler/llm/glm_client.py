# ==================== llm/glm_client.py ====================

import httpx
import json
import time
from typing import List, Dict, Optional, Generator
from dataclasses import dataclass
from abc import ABC, abstractmethod

@dataclass
class ChatMessage:
    """对话消息"""
    role: str  # "user" / "assistant" / "system"
    content: str

@dataclass
class GLMResponse:
    """GLM 响应"""
    content: str
    usage: Dict[str, int]
    finish_reason: str

class LLMClient(ABC):
    """LLM 客户端抽象接口"""

    @abstractmethod
    def chat(self, messages: List[ChatMessage], **kwargs) -> GLMResponse:
        pass

    @abstractmethod
    def chat_json(self, messages: List[ChatMessage], **kwargs) -> dict:
        pass

class GLMClient(LLMClient):
    """
    智谱 GLM API 客户端

    文档: https://open.bigmodel.cn/dev/api
    """

    API_BASE = "https://open.bigmodel.cn/api/paas/v4"

    def __init__(
        self,
        api_key: str,
        model: str = "glm-4",
        timeout: int = 60,
        max_retries: int = 3
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.client = httpx.Client(timeout=timeout)

    def _get_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> GLMResponse:
        """发送对话请求"""
        payload = {
            "model": self.model,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in messages
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }

        for attempt in range(self.max_retries):
            try:
                response = self.client.post(
                    f"{self.API_BASE}/chat/completions",
                    headers=self._get_headers(),
                    json=payload
                )
                response.raise_for_status()
                data = response.json()

                return GLMResponse(
                    content=data["choices"][0]["message"]["content"],
                    usage=data.get("usage", {}),
                    finish_reason=data["choices"][0].get("finish_reason", "stop")
                )

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    time.sleep(2 ** attempt)
                    continue
                raise
            except Exception as e:
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(1)

        raise RuntimeError("GLM API 调用失败")

    def chat_json(
        self,
        messages: List[ChatMessage],
        **kwargs
    ) -> dict:
        """发送对话请求，返回解析后的 JSON"""
        response = self.chat(messages, **kwargs)
        content = response.content.strip()

        # 提取 JSON 代码块
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            content = content[start:end].strip()

        return json.loads(content)

    def chat_stream(
        self,
        messages: List[ChatMessage],
        **kwargs
    ) -> Generator[str, None, None]:
        """流式对话（SSE）"""
        payload = {
            "model": self.model,
            "messages": [
                {"role": m.role, "content": m.content}
                for m in messages
            ],
            "stream": True,
            **kwargs
        }

        with self.client.stream(
            "POST",
            f"{self.API_BASE}/chat/completions",
            headers=self._get_headers(),
            json=payload
        ) as response:
            for line in response.iter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    delta = chunk["choices"][0].get("delta", {})
                    if "content" in delta:
                        yield delta["content"]