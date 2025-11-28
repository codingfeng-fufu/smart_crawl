# ==================== agents/navigator.py ====================

from typing import List
from .base import BaseAgent
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import CleanedPage, ScoredURL

class NavigatorAgent(BaseAgent):
    """
    导航智能体

    职责：分析当前页面，选出最可能找到目标信息的 N 个链接
    """

    def get_system_prompt(self) -> str:
        return """你是一个专业的网页导航专家。分析页面内容和链接，找出最可能包含目标信息的链接。

输出 JSON 格式：
{
    "analysis": "简要分析",
    "candidates": [
        {"url": "完整URL", "score": 0.95, "reason": "选择理由"}
    ]
}

注意：
- score 越高表示越可能找到目标
- 只选择真正相关的链接"""

    def format_input(
        self,
        page: CleanedPage,
        goal: str,
        top_n: int = 3
    ) -> str:
        links_text = "\n".join([
            f"- [{link.anchor_text}]({link.url})\n  上下文: {link.context}"
            for link in page.links[:50]
        ])

        return f"""## 用户目标
{goal}

## 当前页面
标题: {page.title}
URL: {page.url}

## 页面内容摘要
{page.text_content[:2000]}

## 页面链接
{links_text}

请选出最多 {top_n} 个最可能找到目标信息的链接。"""

    def parse_output(self, response: str) -> List[ScoredURL]:
        import json

        content = response.strip()
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end]

        data = json.loads(content)

        return [
            ScoredURL(
                url=item["url"],
                score=item["score"],
                reason=item["reason"]
            )
            for item in data.get("candidates", [])
        ]

    async def navigate(
        self,
        page: CleanedPage,
        goal: str,
        top_n: int = 3
    ) -> List[ScoredURL]:
        return self.run(page, goal, top_n)