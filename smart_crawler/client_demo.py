#!/usr/bin/env python3
# ==================== client_demo.py ====================
"""
Smart Crawler 客户端完整演示
演示意图识别 -> 任务创建 -> 进度监控的完整流程
"""

import sys
import os
import time

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from network.socket_client import CrawlerSocketClient

def print_header(title):
    """打印标题"""
    print()
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)
    print()

def print_section(title):
    """打印章节"""
    print()
    print(f"▶ {title}")
    print("-" * 60)

def demo_intent_recognition(client):
    """演示意图识别功能"""
    print_header("演示 1: 意图识别")

    # 用户输入
    user_prompt = input("请输入您的爬取需求: ").strip()
    if not user_prompt:
        user_prompt = "找一下大学老师的联系方式"
        print(f"使用默认输入: {user_prompt}")

    target_url = input("请输入目标网站 URL (可选，直接回车跳过): ").strip()
    if not target_url:
        target_url = None

    print_section("正在分析意图...")

    try:
        # 调用意图识别
        result = client.analyze_intent(
            prompt=user_prompt,
            target_url=target_url
        )

        print()
        print("✓ 意图分析完成！")
        print()

        # 显示基本信息
        print(f"原始输入: {result.get('original_prompt')}")
        print(f"意图类型: {result.get('intent_type')}")
        print(f"置信度: {result.get('confidence', 0):.2%}")
        print()

        # 显示实体
        entities = result.get('entities', [])
        if entities:
            print("识别的实体:")
            for entity in entities:
                print(f"  • {entity['entity_type']}: {entity['value']} (置信度: {entity['confidence']:.2%})")
            print()

        # 显示歧义
        ambiguities = result.get('ambiguities', [])
        if ambiguities:
            print("⚠️  发现的歧义:")
            for ambiguity in ambiguities:
                print(f"  • {ambiguity}")
            print()

        # 显示候选任务
        enhanced_prompts = result.get('enhanced_prompts', [])
        if enhanced_prompts:
            print(f"生成了 {len(enhanced_prompts)} 个候选任务:")
            print()

            for i, prompt_data in enumerate(enhanced_prompts, 1):
                tags = ", ".join(prompt_data.get('tags', []))
                print(f"  [{i}] {prompt_data['prompt']}")
                print(f"      {prompt_data.get('description', '')}")
                print(f"      具体化程度: {prompt_data.get('specificity_score', 0):.1%}")
                if tags:
                    print(f"      标签: {tags}")

                # 显示推断的字段
                schema = prompt_data.get('inferred_schema')
                if schema and schema.get('type') == 'array':
                    items = schema.get('items', {})
                    props = items.get('properties', {})
                    if props:
                        fields = list(props.keys())
                        print(f"      预期字段: {', '.join(fields)}")
                print()

            # 让用户选择
            print_section("选择任务")
            choice = input(f"请选择一个任务 (1-{len(enhanced_prompts)}) [默认: 2]: ").strip()

            if not choice:
                choice = 2
            else:
                try:
                    choice = int(choice)
                    if choice < 1 or choice > len(enhanced_prompts):
                        choice = 2
                        print(f"无效选择，使用默认: 2")
                except:
                    choice = 2
                    print(f"无效输入，使用默认: 2")

            selected = enhanced_prompts[choice - 1]
            print()
            print(f"✓ 已选择: {selected['prompt']}")

            return selected, target_url

    except Exception as e:
        print(f"❌ 意图识别失败: {e}")
        return None, None

def demo_task_creation(client, selected_prompt, target_url):
    """演示任务创建"""
    print_header("演示 2: 创建爬取任务")

    if not selected_prompt:
        print("⚠️  未选择任务，跳过")
        return None

    goal = selected_prompt['prompt']
    schema = selected_prompt.get('inferred_schema')

    if not target_url:
        target_url = input("请输入目标网站 URL: ").strip()
        if not target_url:
            print("❌ 未提供 URL，无法创建任务")
            return None

    print(f"任务目标: {goal}")
    print(f"目标网站: {target_url}")
    print()

    # 配置参数
    config = {
        "max_depth": 3,
        "max_branches": 3,
        "max_pages": 50
    }

    print("任务配置:")
    print(f"  最大深度: {config['max_depth']}")
    print(f"  每层最多分支: {config['max_branches']}")
    print(f"  最大页面数: {config['max_pages']}")
    print()

    try:
        print("正在创建任务...")
        task_id = client.create_task(
            goal=goal,
            root_url=target_url,
            config=config
        )

        print()
        print(f"✓ 任务创建成功！")
        print(f"任务 ID: {task_id}")

        return task_id

    except Exception as e:
        print(f"❌ 任务创建失败: {e}")
        return None

def demo_task_monitoring(client, task_id):
    """演示任务监控"""
    print_header("演示 3: 监控任务进度")

    if not task_id:
        print("⚠️  未创建任务，跳过")
        return

    print(f"监控任务: {task_id}")
    print("(实时显示进度更新...)\n")

    # 注册回调
    def on_progress(data):
        progress = data.get('progress', {})
        print(f"  [进度] 已爬取: {progress.get('pages_crawled', 0)} | "
              f"队列中: {progress.get('pages_queued', 0)} | "
              f"已找到: {progress.get('items_found', 0)} 条数据")

    def on_item_found(data):
        item = data.get('item', {})
        print(f"  [数据] 发现新数据: {item}")

    def on_completed(data):
        print()
        print("✓ 任务完成！")
        result = data.get('result', {})
        total = result.get('total', 0)
        print(f"共找到 {total} 条数据")

    def on_error(data):
        error = data.get('error', 'Unknown error')
        print(f"❌ 错误: {error}")

    client.on_progress(on_progress)
    client.on_item_found(on_item_found)
    client.on_completed(on_completed)
    client.on_error(on_error)

    # 定期查询状态
    print("按 Ctrl+C 停止监控")
    print()

    try:
        for i in range(60):  # 最多监控 60 秒
            time.sleep(1)

            # 每 5 秒查询一次
            if i % 5 == 0:
                try:
                    status = client.query_task(task_id)
                    task_status = status.get('status')
                    if task_status in ['completed', 'failed', 'cancelled']:
                        print(f"\n任务已结束，状态: {task_status}")
                        break
                except:
                    pass

    except KeyboardInterrupt:
        print("\n\n停止监控")

    # 获取最终结果
    print_section("获取任务结果")
    try:
        result = client.get_result(task_id)
        results = result.get('results', [])
        total = result.get('total', 0)

        print(f"任务 ID: {task_id}")
        print(f"共找到 {total} 条数据")
        print()

        if results:
            print("前 5 条数据预览:")
            for i, item in enumerate(results[:5], 1):
                # 移除元数据
                data = {k: v for k, v in item.items() if not k.startswith('_')}
                print(f"\n  [{i}] {data}")

    except Exception as e:
        print(f"获取结果失败: {e}")

def main():
    """主函数"""
    print_header("Smart Crawler 客户端完整演示")

    # 连接服务器
    print("正在连接服务器...")
    client = CrawlerSocketClient('localhost', 9527)

    try:
        client.connect()
        print("✓ 已连接到服务器")
        print()

        # 演示 1: 意图识别
        selected_prompt, target_url = demo_intent_recognition(client)

        # 演示 2: 创建任务
        if selected_prompt:
            task_id = demo_task_creation(client, selected_prompt, target_url)

            # 演示 3: 监控任务
            if task_id:
                demo_task_monitoring(client, task_id)

        print_header("演示完成")
        print("感谢使用 Smart Crawler！")
        print()

    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n正在断开连接...")
        client.disconnect()
        print("已断开连接")

if __name__ == "__main__":
    main()