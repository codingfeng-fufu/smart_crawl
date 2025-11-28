
#!/usr/bin/env python3
"""查看爬取结果"""
import requests
import json

API_BASE = 'http://localhost:8000/api/v1'
TASK_ID = 'task_e1aa2eabc483'

# 查询任务状态
print("=" * 60)
print("查询任务状态")
print("=" * 60)
response = requests.get(f'{API_BASE}/tasks/{TASK_ID}')
status = response.json()
print(json.dumps(status, indent=2, ensure_ascii=False))

# 获取结果
print("\n" + "=" * 60)
print("获取任务结果")
print("=" * 60)
response = requests.get(f'{API_BASE}/tasks/{TASK_ID}/results')
results = response.json()

print(f"总共找到 {results.get('total', 0)} 条数据\n")

if results.get('data'):
    print(f"展示前 10 条数据:")
    for i, item in enumerate(results['data'][:10], 1):
        print(f"\n[数据项 {i}]")
        print(json.dumps(item, indent=2, ensure_ascii=False))

print("\n" + "=" * 60)
print("完成!")
print("=" * 60)
