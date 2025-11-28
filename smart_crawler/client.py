#!/usr/bin/env python3
# ==================== client.py ====================
"""
Smart Crawler 客户端示例
"""

import sys
import os
import time

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from network.socket_client import CrawlerSocketClient

def main():
    """主函数"""
    print("=" * 60)
    print("Smart Crawler Client")
    print("=" * 60)

    # Connect to server
    client = CrawlerSocketClient('localhost', 9527)

    try:
        print("Connecting to server...")
        client.connect()
        print("✓ Connected!\n")

        # Example 1: Analyze intent
        print("Example 1: Intent Analysis")
        print("-" * 40)
        prompt = "找一下大学老师的联系方式"
        print(f"User prompt: {prompt}")

        result = client.analyze_intent(
            prompt=prompt,
            target_url="https://example.edu.cn"
        )

        print(f"Intent type: {result.get('intent_type')}")
        print(f"Confidence: {result.get('confidence')}")
        print(f"Enhanced prompts: {len(result.get('enhanced_prompts', []))}")
        print()

        # Example 2: Create task
        print("Example 2: Create Crawl Task")
        print("-" * 40)

        task_id = client.create_task(
            goal="获取教师姓名和邮箱",
            root_url="https://example.edu.cn",
            config={"max_depth": 3, "max_branches": 5}
        )

        print(f"✓ Task created: {task_id}\n")

        # Example 3: Query task status
        print("Example 3: Query Task Status")
        print("-" * 40)

        status = client.query_task(task_id)
        print(f"Status: {status.get('status')}")
        print(f"Progress: {status.get('progress')}")
        print()

        # Register callbacks
        def on_progress(data):
            print(f"[Progress] {data}")

        def on_item_found(data):
            print(f"[Item Found] {data}")

        def on_completed(data):
            print(f"[Completed] Task {data.get('task_id')} finished!")

        client.on_progress(on_progress)
        client.on_item_found(on_item_found)
        client.on_completed(on_completed)

        print("Listening for updates... (press Ctrl+C to stop)")
        time.sleep(5)

    except KeyboardInterrupt:
        print("\n\nStopping...")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.disconnect()
        print("Disconnected.")

if __name__ == "__main__":
    main()