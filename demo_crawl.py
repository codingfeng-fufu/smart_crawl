#!/usr/bin/env python3
"""完整演示爬取流程"""
import requests
import time
import json

API_BASE = 'http://localhost:8000/api/v1'

print("=" * 60)
print("Smart Crawler - 爬取演示")
print("目标网站: https://www.cufe.edu.cn/")
print("=" * 60)

# 1. 创建任务
print("\n[步骤 1] 创建爬取任务...")
response = requests.post(
    f'{API_BASE}/tasks',
    json={
        'goal': '获取中央财经大学网站的主要内容和链接信息',
        'root_url': 'https://www.cufe.edu.cn/',
        'config': {
            'max_depth': 2,
            'max_pages': 20,
            'max_branches': 3,
            'request_delay': 1000
        }
    }
)

if response.status_code != 201:
    print(f"创建任务失败: {response.text}")
    exit(1)

result = response.json()
task_id = result['task_id']
print(f"任务创建成功!")
print(f"任务ID: {task_id}")
print(f"状态: {result['status']}")

# 2. 监控进度
print(f"\n[步骤 2] 监控任务进度...")
print("-" * 60)

max_checks = 30
for i in range(max_checks):
    time.sleep(3)

    response = requests.get(f'{API_BASE}/tasks/{task_id}')
    if response.status_code != 200:
        print(f"查询失败: {response.text}")
        break

    status_data = response.json()
    status = status_data.get('status')
    progress = status_data.get('progress', {})

    print(f"\r[{i+1:2d}/{max_checks}] 状态:{status:12s} | "
          f"爬取:{progress.get('pages_crawled', 0):3d} | "
          f"队列:{progress.get('pages_queued', 0):3d} | "
          f"失败:{progress.get('pages_failed', 0):3d} | "
          f"数据:{progress.get('items_found', 0):3d}",
          end='', flush=True)

    if status in ['completed', 'failed', 'timeout']:
        print()  # 换行
        break

# 3. 获取结果
print(f"\n\n[步骤 3] 获取爬取结果...")
print("-" * 60)

response = requests.get(f'{API_BASE}/tasks/{task_id}/results')
if response.status_code == 200:
    results = response.json()
    total = results.get('total', 0)
    data = results.get('data', [])

    print(f"总共找到 {total} 条数据")

    if data:
        print(f"\n展示前 5 条数据:\n")
        for i, item in enumerate(data[:5], 1):
            print(f"[{i}] {json.dumps(item, ensure_ascii=False, indent=2)}")
            print()

    # 4. 最终统计
    print("=" * 60)
    print("最终统计")
    print("=" * 60)
    print(f"任务ID: {task_id}")
    print(f"任务状态: {status_data.get('status')}")
    print(f"爬取页面: {progress.get('pages_crawled', 0)} 页")
    print(f"失败页面: {progress.get('pages_failed', 0)} 页")
    print(f"找到数据: {total} 条")
    print("=" * 60)
else:
    print(f"获取结果失败: {response.text}")

print("\n演示完成!")
