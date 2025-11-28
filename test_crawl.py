#!/usr/bin/env python3
"""
测试爬取 www.cufe.edu.cn 网站
"""
import requests
import time
import json

API_BASE = 'http://localhost:8000/api/v1'

def create_task():
    """创建爬取任务"""
    print("=" * 60)
    print("创建爬取任务...")
    print("=" * 60)

    response = requests.post(
        f'{API_BASE}/tasks',
        json={
            'goal': '获取中央财经大学网站的主要内容和链接信息',
            'root_url': 'https://www.cufe.edu.cn/',
            'config': {
                'max_depth': 3,
                'max_pages': 50,
                'max_branches': 5,
                'request_delay': 1000
            }
        }
    )

    print(f"状态码: {response.status_code}")
    result = response.json()
    print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")

    if response.status_code == 201:
        return result['task_id']
    else:
        print(f"创建任务失败!")
        return None

def check_task_status(task_id):
    """查询任务状态"""
    print("\n" + "=" * 60)
    print(f"查询任务状态: {task_id}")
    print("=" * 60)

    response = requests.get(f'{API_BASE}/tasks/{task_id}')
    result = response.json()
    print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
    return result

def get_task_results(task_id):
    """获取任务结果"""
    print("\n" + "=" * 60)
    print(f"获取任务结果: {task_id}")
    print("=" * 60)

    response = requests.get(f'{API_BASE}/tasks/{task_id}/results')
    result = response.json()
    print(f"总共找到 {result.get('total', 0)} 条数据")

    if result.get('data'):
        print(f"\n前 5 条数据:")
        for i, item in enumerate(result['data'][:5], 1):
            print(f"\n[{i}]")
            print(json.dumps(item, indent=2, ensure_ascii=False))

    return result

def main():
    print("\n" + "=" * 60)
    print("开始爬取 https://www.cufe.edu.cn/")
    print("=" * 60 + "\n")

    # 1. 创建任务
    task_id = create_task()
    if not task_id:
        print("任务创建失败，退出")
        return

    print(f"\n[OK] 任务已创建，ID: {task_id}")

    # 2. 监控任务进度
    print("\n开始监控任务进度...")
    max_checks = 60  # 最多检查 60 次
    check_count = 0

    while check_count < max_checks:
        check_count += 1
        time.sleep(5)  # 每 5 秒检查一次

        status_result = check_task_status(task_id)
        status = status_result.get('status')
        progress = status_result.get('progress', {})

        print(f"\n[检查 {check_count}/{max_checks}] 状态: {status}")
        print(f"  - 已爬取页面: {progress.get('pages_crawled', 0)}")
        print(f"  - 队列中页面: {progress.get('pages_queued', 0)}")
        print(f"  - 失败页面: {progress.get('pages_failed', 0)}")
        print(f"  - 找到数据: {progress.get('items_found', 0)}")

        if status in ['completed', 'failed']:
            break

    # 3. 获取结果
    if status_result.get('status') == 'completed':
        print("\n[OK] 任务完成！获取结果...")
        results = get_task_results(task_id)

        print("\n" + "=" * 60)
        print("最终统计")
        print("=" * 60)
        print(f"任务ID: {task_id}")
        print(f"任务状态: {status_result.get('status')}")
        print(f"总数据量: {results.get('total', 0)} 条")
        print(f"爬取页面: {progress.get('pages_crawled', 0)} 页")
    else:
        print(f"\n[ERROR] 任务状态: {status_result.get('status')}")

    print("\n" + "=" * 60)
    print("爬取流程完成!")
    print("=" * 60 + "\n")

if __name__ == '__main__':
    main()
