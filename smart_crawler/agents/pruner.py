# ==================== agents/pruner.py ====================

from typing import List
from .base import BaseAgent
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import CleanedPage, PruneDecision

class PrunerAgent(BaseAgent):
    """
    剪枝智能体

    职责：判断当前分支是否值得继续探索
    """

    def get_system_prompt(self) -> str:
        return """你是一个搜索效率专家。判断当前的网页爬取分支是否还有可能找到目标信息。

判断依据：
1. 页面主题是否与目标相关
2. 页面链接是否可能通向目标
3. 是否已经偏离目标方向

输出 JSON 格式：
{
    "should_prune": true/false,
    "confidence": 0.85,
    "reason": "判断理由"
}

注意：宁可多探索也不要误剪掉有价值的分支"""

    def format_input(
        self,
        page: CleanedPage,
        goal: str,
        path: List[str]
    ) -> str:
        path_text = " → ".join(path[-5:])

        return f"""## 用户目标
{goal}

## 访问路径
{path_text}

## 当前页面
标题: {page.title}
URL: {page.url}

## 页面内容摘要
{page.text_content[:1500]}

## 链接数量
{len(page.links)} 个链接

请判断是否应该剪枝。"""

    def parse_output(self, response: str) -> PruneDecision:
        import json

        content = response.strip()
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end]

        data = json.loads(content)

        return PruneDecision(
            should_prune=data.get("should_prune", False),
            confidence=data.get("confidence", 0.0),
            reason=data.get("reason", "")
        )

    async def should_prune(
        self,
        page: CleanedPage,
        goal: str,
        path: List[str]
    ) -> PruneDecision:
        return self.run(page, goal, path)