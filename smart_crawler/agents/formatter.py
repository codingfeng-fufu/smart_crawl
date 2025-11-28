# ==================== agents/formatter.py ====================

from typing import List, Optional
from .base import BaseAgent
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import FormattedResult

class FormatterAgent(BaseAgent):
    """
    格式化智能体

    职责：处理原始数据，使其符合用户期望的格式

    功能：
    1. 数据清洗和规范化
    2. 字段重命名和映射
    3. 去重和合并
    4. 格式转换
    5. 质量评估
    """

    def get_system_prompt(self) -> str:
        return """你是一个专业的数据格式化专家。将爬虫提取的原始数据处理成用户期望的最终格式。

职责：
1. **数据清洗**: 移除无效、不完整或错误的数据
2. **格式规范化**: 统一日期、电话、邮箱格式等
3. **字段映射**: 将原始字段名映射到期望的字段名
4. **去重合并**: 识别并合并重复记录
5. **质量评估**: 评估数据的完整性和可靠性

输出 JSON 格式：
{
    "data": [{"标准字段1": "规范化的值1"}],
    "summary": "数据处理总结",
    "quality_score": 0.92,
    "warnings": ["警告信息"],
    "statistics": {
        "total_raw": 50,
        "total_valid": 45,
        "duplicates_removed": 3
    }
}"""

    def format_input(
        self,
        raw_data: List[dict],
        goal: str,
        output_schema: Optional[dict] = None
    ) -> str:
        import json

        raw_data_text = json.dumps(raw_data, ensure_ascii=False, indent=2)

        schema_text = ""
        if output_schema:
            schema_text = f"\n## 期望输出格式\n```json\n{json.dumps(output_schema, ensure_ascii=False, indent=2)}\n```"

        return f"""## 用户原始目标
{goal}
{schema_text}

## 原始提取数据
共 {len(raw_data)} 条记录

```json
{raw_data_text}
```

请处理这些数据，使其符合用户期望格式。"""

    def parse_output(self, response: str) -> FormattedResult:
        import json

        content = response.strip()
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end]

        data = json.loads(content)

        return FormattedResult(
            data=data.get("data", []),
            summary=data.get("summary", ""),
            quality_score=data.get("quality_score", 0.0),
            warnings=data.get("warnings", [])
        )

    async def format(
        self,
        raw_data: List[dict],
        goal: str,
        output_schema: Optional[dict] = None
    ) -> FormattedResult:
        return self.run(raw_data, goal, output_schema)