# ==================== agents/intent_recognizer.py ====================

from typing import List, Optional
from dataclasses import dataclass, field
from enum import Enum

from .base import BaseAgent

class IntentType(Enum):
    """意图类型"""
    CONTACT_INFO = "contact_info"        # 联系方式
    PERSONNEL_LIST = "personnel_list"    # 人员列表
    ARTICLE_CONTENT = "article_content"  # 文章内容
    DOCUMENT_FILE = "document_file"      # 文档文件
    EVENT_INFO = "event_info"            # 活动信息
    PRODUCT_INFO = "product_info"        # 产品信息
    GENERAL_DATA = "general_data"        # 通用数据
    UNKNOWN = "unknown"                  # 未知类型

@dataclass
class ExtractedEntity:
    """提取的实体"""
    entity_type: str      # 实体类型：organization, person_type, data_field, etc.
    value: str            # 实体值
    confidence: float     # 置信度

@dataclass
class EnhancedPrompt:
    """增强后的 Prompt"""
    prompt: str                          # 增强后的提示词
    description: str                     # 描述说明
    specificity_score: float             # 具体化程度评分
    inferred_schema: Optional[dict]      # 推断的输出数据结构
    tags: List[str] = field(default_factory=list)  # 标签

@dataclass
class IntentRecognitionResult:
    """意图识别结果"""
    original_prompt: str                 # 原始输入
    intent_type: IntentType              # 意图类型
    confidence: float                    # 置信度
    entities: List[ExtractedEntity]      # 提取的实体
    ambiguities: List[str]               # 歧义列表
    enhanced_prompts: List[EnhancedPrompt]  # 候选 Prompt
    analysis: str                        # 分析说明

class IntentRecognizerAgent(BaseAgent):
    """
    意图识别智能体

    职责：
    1. 分析用户的模糊输入
    2. 识别意图类型和关键实体
    3. 检测歧义和不明确之处
    4. 生成多个具体化的候选 Prompt
    5. 推断可能的输出数据结构
    """

    def get_system_prompt(self) -> str:
        return """你是一个专业的意图识别和需求分析专家。分析用户的网页数据抓取需求，识别模糊之处，并生成更具体的任务描述。

## 工作流程

### 1. 意图分类
根据用户需求，判断属于以下哪种类型：
- contact_info: 联系方式（邮箱、电话、地址等）
- personnel_list: 人员列表（教师、员工、成员等）
- article_content: 文章、新闻、通知内容
- document_file: 文档文件（PDF、Word等）
- event_info: 活动、会议、讲座信息
- product_info: 产品、服务信息
- general_data: 其他类型的数据

### 2. 实体识别
从用户输入中识别关键实体：
- organization: 组织名称（如：信息学院、计算机系）
- person_type: 人员类型（如：教师、学生、教授）
- data_field: 数据字段（如：邮箱、电话、姓名）
- time_range: 时间范围（如：2024年、本学期）
- scope: 范围限定（如：全体、在职）
- condition: 筛选条件（如：教授职称）

### 3. 歧义检测
识别输入中的模糊之处：
- 范围不明确（"老师"是指全体还是某个学院？）
- 字段不明确（"联系方式"包括哪些信息？）
- 条件不明确（需要什么样的筛选条件？）

### 4. 生成候选 Prompt
生成 3-5 个不同具体程度的候选任务描述：
- 简洁版：最基础的需求
- 标准版：常见的完整需求（推荐）
- 详细版：包含更多字段
- 特定版：针对特殊场景

### 5. 推断数据结构
为每个候选 Prompt 推断输出的 JSON Schema

## 输出格式（必须是有效的 JSON）

```json
{
    "original_prompt": "用户原始输入",
    "intent_type": "contact_info",
    "confidence": 0.85,
    "entities": [
        {
            "entity_type": "organization",
            "value": "信息学院",
            "confidence": 0.95
        },
        {
            "entity_type": "person_type",
            "value": "教师",
            "confidence": 0.90
        },
        {
            "entity_type": "data_field",
            "value": "邮箱",
            "confidence": 0.85
        }
    ],
    "ambiguities": [
        "联系方式具体指哪些信息不明确",
        "教师范围是否包括退休教师不明确"
    ],
    "enhanced_prompts": [
        {
            "prompt": "获取信息学院全体在职教师的电子邮箱地址",
            "description": "仅邮箱 - 最基础的联系方式",
            "specificity_score": 0.9,
            "inferred_schema": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "姓名"},
                        "email": {"type": "string", "format": "email", "description": "邮箱"}
                    },
                    "required": ["name", "email"]
                }
            },
            "tags": ["简洁", "邮箱"]
        },
        {
            "prompt": "获取信息学院全体教师的姓名、职称、邮箱、办公电话",
            "description": "标准联系信息 - 包含常用字段",
            "specificity_score": 0.95,
            "inferred_schema": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "姓名"},
                        "title": {"type": "string", "description": "职称"},
                        "email": {"type": "string", "format": "email", "description": "邮箱"},
                        "phone": {"type": "string", "description": "办公电话"}
                    },
                    "required": ["name"]
                }
            },
            "tags": ["标准", "推荐"]
        },
        {
            "prompt": "获取信息学院全体教师的完整信息：姓名、职称、研究方向、邮箱、办公电话、办公室地址",
            "description": "详细信息 - 包含所有可能的字段",
            "specificity_score": 0.98,
            "inferred_schema": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "title": {"type": "string"},
                        "research": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "office": {"type": "string"}
                    }
                }
            },
            "tags": ["详细", "完整"]
        },
        {
            "prompt": "获取信息学院所有教授的姓名和邮箱",
            "description": "仅教授 - 限定职称范围",
            "specificity_score": 0.92,
            "inferred_schema": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"}
                    }
                }
            },
            "tags": ["筛选", "教授"]
        }
    ],
    "analysis": "用户希望获取信息学院教师的联系方式。原始输入较为模糊，未明确指定具体的联系方式字段和人员范围。生成了4个不同具体程度的候选任务，从最简单的仅获取邮箱，到获取完整信息，以及针对特定职称的筛选。推荐使用标准版，包含姓名、职称、邮箱和办公电话。"
}
```

注意事项：
1. 必须输出有效的 JSON 格式
2. 所有字段都必须填写
3. enhanced_prompts 至少包含 3 个候选
4. 每个候选的 inferred_schema 要符合 JSON Schema 规范
5. 分析要具体、有针对性"""

    def format_input(
        self,
        user_prompt: str,
        target_url: Optional[str] = None,
        context: Optional[str] = None
    ) -> str:
        url_section = f"\n## 目标网站\n{target_url}" if target_url else ""
        context_section = f"\n## 额外上下文\n{context}" if context else ""

        return f"""## 用户输入
"{user_prompt}"
{url_section}{context_section}

请分析这个需求，识别意图，并生成多个具体化的候选任务描述。"""

    def parse_output(self, response: str) -> IntentRecognitionResult:
        import json

        content = response.strip()

        # 提取 JSON 代码块
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            content = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            content = content[start:end].strip()

        # 解析 JSON
        data = json.loads(content)

        # 解析实体
        entities = [
            ExtractedEntity(
                entity_type=e.get("entity_type", ""),
                value=e.get("value", ""),
                confidence=e.get("confidence", 0.0)
            )
            for e in data.get("entities", [])
        ]

        # 解析增强的 Prompt
        enhanced_prompts = [
            EnhancedPrompt(
                prompt=p.get("prompt", ""),
                description=p.get("description", ""),
                specificity_score=p.get("specificity_score", 0.0),
                inferred_schema=p.get("inferred_schema"),
                tags=p.get("tags", [])
            )
            for p in data.get("enhanced_prompts", [])
        ]

        # 解析意图类型
        try:
            intent_type = IntentType(data.get("intent_type", "unknown"))
        except ValueError:
            intent_type = IntentType.UNKNOWN

        return IntentRecognitionResult(
            original_prompt=data.get("original_prompt", ""),
            intent_type=intent_type,
            confidence=data.get("confidence", 0.0),
            entities=entities,
            ambiguities=data.get("ambiguities", []),
            enhanced_prompts=enhanced_prompts,
            analysis=data.get("analysis", "")
        )

    def recognize(
        self,
        user_prompt: str,
        target_url: Optional[str] = None,
        context: Optional[str] = None
    ) -> IntentRecognitionResult:
        """识别用户意图"""
        return self.run(user_prompt, target_url, context)

    def quick_enhance(
        self,
        user_prompt: str,
        num_candidates: int = 4
    ) -> List[EnhancedPrompt]:
        """快速生成增强的候选 Prompt"""
        result = self.recognize(user_prompt)
        return result.enhanced_prompts[:num_candidates]