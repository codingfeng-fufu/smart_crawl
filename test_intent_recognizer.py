#!/usr/bin/env python3
"""
测试意图识别 Agent
"""

import os
import sys

# 添加路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'smart_crawler'))

from llm.glm_client import GLMClient
from agents.intent_recognizer import IntentRecognizerAgent

def test_intent_recognizer():
    """测试意图识别功能"""

    # 检查是否配置了 API Key
    api_key = os.getenv("GLM_API_KEY")
    if not api_key:
        print("⚠️  未配置 GLM_API_KEY 环境变量")
        print("请在 .env 文件中配置或执行：")
        print("export GLM_API_KEY=your_api_key")
        return

    print("=" * 60)
    print("意图识别 Agent 测试")
    print("=" * 60)
    print()

    # 创建 LLM 客户端和意图识别 Agent
    print("初始化 GLM 客户端...")
    llm_client = GLMClient(api_key=api_key, model="glm-4")
    intent_agent = IntentRecognizerAgent(llm_client)
    print("✓ 初始化完成")
    print()

    # 测试用例
    test_cases = [
        {
            "prompt": "找一下信息学院老师的联系方式",
            "target_url": "https://www.example-university.edu.cn"
        },
        {
            "prompt": "获取计算机系的新闻通知",
            "target_url": "https://cs.example.edu.cn"
        },
        {
            "prompt": "下载所有课程的PPT",
            "target_url": "https://course.example.edu.cn"
        }
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"【测试用例 {i}】")
        print(f"用户输入: {test_case['prompt']}")
        print(f"目标网站: {test_case['target_url']}")
        print()

        try:
            # 调用意图识别
            print("正在分析意图...")
            result = intent_agent.recognize(
                user_prompt=test_case['prompt'],
                target_url=test_case['target_url']
            )

            # 显示结果
            print(f"✓ 意图识别完成！")
            print()
            print(f"意图类型: {result.intent_type.value}")
            print(f"置信度: {result.confidence:.2f}")
            print()

            # 显示实体
            if result.entities:
                print("识别的实体:")
                for entity in result.entities:
                    print(f"  - {entity.entity_type}: {entity.value} (置信度: {entity.confidence:.2f})")
                print()

            # 显示歧义
            if result.ambiguities:
                print("发现的歧义:")
                for ambiguity in result.ambiguities:
                    print(f"  - {ambiguity}")
                print()

            # 显示候选 Prompt
            print(f"生成了 {len(result.enhanced_prompts)} 个候选任务:")
            for j, enhanced in enumerate(result.enhanced_prompts, 1):
                tags_str = ", ".join(enhanced.tags) if enhanced.tags else "无标签"
                print(f"\n  [{j}] {enhanced.prompt}")
                print(f"      描述: {enhanced.description}")
                print(f"      具体化程度: {enhanced.specificity_score:.2f}")
                print(f"      标签: {tags_str}")

                # 显示推断的数据结构（简化）
                if enhanced.inferred_schema:
                    schema_type = enhanced.inferred_schema.get('type', 'unknown')
                    if schema_type == 'array':
                        items = enhanced.inferred_schema.get('items', {})
                        props = items.get('properties', {})
                        fields = list(props.keys())
                        print(f"      预期字段: {', '.join(fields)}")

            print()
            print(f"分析说明: {result.analysis}")

        except Exception as e:
            print(f"❌ 错误: {e}")

        print()
        print("-" * 60)
        print()

    print("=" * 60)
    print("测试完成！")
    print("=" * 60)

if __name__ == "__main__":
    test_intent_recognizer()