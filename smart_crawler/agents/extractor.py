# ==================== agents/extractor.py ====================

from typing import Optional
from .base import BaseAgent
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import CleanedPage, ExtractionResult

class ExtractorAgent(BaseAgent):
    """
    提取智能体

    职责：判断页面是否包含目标信息，如果有则提取
    """

    def get_system_prompt(self) -> str:
        return """你是一个专业的信息提取专家。从网页内容中识别并提取用户需要的信息。

输出 JSON 格式：
{
    "found": true/false,
    "confidence": 0.95,
    "data": [{"字段1": "值1", "字段2": "值2"}],
    "notes": "补充说明"
}

注意：
- found 为 true 时必须提供 data
- 确保提取的数据准确"""

    def format_input(
        self,
        page: CleanedPage,
        goal: str,
        schema: Optional[dict] = None
    ) -> str:
        schema_text = ""
        if schema:
            import json
            schema_text = f"\n## 期望格式\n```json\n{json.dumps(schema, ensure_ascii=False, indent=2)}\n```"

        return f"""## 用户目标
{goal}
{schema_text}

## 当前页面
标题: {page.title}
URL: {page.url}

## 页面内容
{page.text_content[:4000]}

请判断页面是否包含目标信息，如果有请提取。"""

    def parse_output(self, response: str) -> ExtractionResult:
        import json

        content = response.strip()
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end]

        data = json.loads(content)

        return ExtractionResult(
            found=data.get("found", False),
            data=data.get("data", []),
            confidence=data.get("confidence", 0.0)
        )

    async def extract(
        self,
        page: CleanedPage,
        goal: str,
        schema: Optional[dict] = None
    ) -> ExtractionResult:
        return self.run(page, goal, schema)