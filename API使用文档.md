# Smart Crawler REST API 使用文档

## 📡 API 服务器信息

- **Base URL**: `http://localhost:8000/api/v1`
- **文档地址**: `http://localhost:8000/docs` (Swagger UI)
- **ReDoc**: `http://localhost:8000/redoc`
- **WebSocket**: `ws://localhost:8000/ws`

## 🚀 快速开始

### 启动 API 服务器

```bash
# 方法 1: 使用启动脚本
python start_api.py

# 方法 2: 直接使用 uvicorn
uvicorn smart_crawler.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 打开前端演示页面

```bash
# 在浏览器中打开
frontend_demo.html
```

## 📚 API 端点

### 1. 意图识别 API

#### POST `/api/v1/intent/analyze`

分析用户的模糊输入，生成具体化的候选任务。

**请求体**:
```json
{
  "prompt": "找一下信息学院老师的联系方式",
  "target_url": "https://www.example-university.edu.cn",
  "context": null
}
```

**响应**:
```json
{
  "original_prompt": "找一下信息学院老师的联系方式",
  "intent_type": "contact_info",
  "confidence": 0.85,
  "entities": [
    {
      "entity_type": "organization",
      "value": "信息学院",
      "confidence": 0.95
    }
  ],
  "ambiguities": [
    "联系方式具体指哪些信息不明确"
  ],
  "enhanced_prompts": [
    {
      "prompt": "获取信息学院全体教师的姓名、职称、邮箱",
      "description": "标准联系信息",
      "specificity_score": 0.95,
      "inferred_schema": {...},
      "tags": ["标准", "推荐"]
    }
  ],
  "analysis": "分析说明..."
}
```

---

### 2. 任务管理 API

#### POST `/api/v1/tasks`

创建一个新的爬取任务。

**请求体**:
```json
{
  "goal": "获取信息学院全体教师的姓名、职称、邮箱",
  "root_url": "https://www.example-university.edu.cn",
  "config": {
    "max_depth": 4,
    "max_branches": 5,
    "max_pages": 100,
    "timeout_per_page": 30,
    "request_delay": 1000
  }
}
```

**响应** (201 Created):
```json
{
  "task_id": "task_a1b2c3d4e5f6",
  "status": "pending",
  "created_at": "2024-01-15T10:30:00Z",
  "message": "任务已创建"
}
```

#### GET `/api/v1/tasks/{task_id}`

查询任务状态。

**响应**:
```json
{
  "task_id": "task_a1b2c3d4e5f6",
  "status": "running",
  "goal": "获取信息学院全体教师的姓名、职称、邮箱",
  "progress": {
    "pages_crawled": 15,
    "pages_queued": 8,
    "pages_failed": 1,
    "items_found": 12
  },
  "created_at": "2024-01-15T10:30:00Z",
  "started_at": "2024-01-15T10:30:05Z"
}
```

#### GET `/api/v1/tasks`

获取任务列表（支持筛选和分页）。

**查询参数**:
- `status`: 任务状态筛选（pending/running/completed/failed）
- `limit`: 每页数量（默认 20）
- `offset`: 偏移量（默认 0）

**响应**:
```json
{
  "tasks": [...],
  "total": 45,
  "offset": 0,
  "limit": 20
}
```

#### POST `/api/v1/tasks/{task_id}/cancel`

取消任务。

**响应**:
```json
{
  "success": true,
  "message": "任务 task_xxx 已取消",
  "task_id": "task_xxx"
}
```

---

### 3. 结果查询 API

#### GET `/api/v1/tasks/{task_id}/results`

获取任务的爬取结果。

**查询参数**:
- `format`: 返回格式（默认 json）
- `limit`: 返回数量限制（默认 100）

**响应**:
```json
{
  "task_id": "task_a1b2c3d4e5f6",
  "total": 45,
  "data": [
    {
      "name": "张三",
      "title": "教授",
      "email": "zhangsan@example.edu.cn",
      "_metadata": {
        "source_url": "https://...",
        "extracted_at": "2024-01-15T10:33:12Z"
      }
    }
  ],
  "format": "json"
}
```

#### POST `/api/v1/tasks/{task_id}/results/export`

导出任务结果。

**请求体**:
```json
{
  "format": "json",
  "include_metadata": true
}
```

---

### 4. 配置 API

#### GET `/api/v1/config/defaults`

获取默认配置。

**响应**:
```json
{
  "crawl_config": {
    "max_depth": 5,
    "max_branches": 3,
    "max_pages": 100,
    "max_concurrent": 5,
    "timeout_per_page": 30,
    "total_timeout": 600,
    "same_domain_only": true,
    "request_delay": 1000
  }
}
```

#### POST `/api/v1/config/validate-url`

验证 URL 是否有效。

**请求体**:
```json
{
  "url": "www.example.com"
}
```

**响应**:
```json
{
  "valid": true,
  "message": "URL 有效",
  "normalized_url": "https://www.example.com/"
}
```

---

### 5. 系统状态 API

#### GET `/api/v1/config/health`

健康检查。

**响应**:
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "orchestrator": "ok",
    "glm_api": "ok",
    "socket_server": "ok",
    "rest_api": "ok"
  }
}
```

#### GET `/api/v1/config/usage`

使用统计。

**响应**:
```json
{
  "total_tasks": 150,
  "running_tasks": 3,
  "completed_tasks": 140,
  "failed_tasks": 7,
  "total_pages_crawled": 5420,
  "total_items_found": 2315
}
```

---

## 🔌 WebSocket 实时通信

### 连接 WebSocket

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

ws.onopen = () => {
    console.log('WebSocket 已连接');

    // 订阅任务
    ws.send(JSON.stringify({
        action: 'subscribe',
        task_id: 'task_xxx'
    }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('收到消息:', data);

    switch(data.event) {
        case 'task.progress':
            // 进度更新
            console.log('进度:', data.data);
            break;
        case 'task.item_found':
            // 发现新数据
            console.log('新数据:', data.data);
            break;
        case 'task.completed':
            // 任务完成
            console.log('任务完成:', data.data);
            break;
    }
};
```

### WebSocket 事件类型

1. **task.progress** - 任务进度更新
```json
{
  "event": "task.progress",
  "task_id": "task_xxx",
  "data": {
    "pages_crawled": 15,
    "pages_queued": 8,
    "items_found": 12
  }
}
```

2. **task.item_found** - 发现新数据
```json
{
  "event": "task.item_found",
  "task_id": "task_xxx",
  "data": {
    "item": {...},
    "source_url": "https://..."
  }
}
```

3. **task.completed** - 任务完成
```json
{
  "event": "task.completed",
  "task_id": "task_xxx",
  "data": {
    "status": "completed",
    "total_items": 45
  }
}
```

---

## 🌐 CORS 配置

API 已配置 CORS 允许跨域访问，可以从任何前端应用调用。

生产环境建议限制允许的域名：

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-frontend-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 📝 使用示例

### Python 示例

```python
import requests

API_BASE = 'http://localhost:8000/api/v1'

# 1. 意图识别
response = requests.post(f'{API_BASE}/intent/analyze', json={
    'prompt': '找一下老师的邮箱',
    'target_url': 'https://example.edu.cn'
})
result = response.json()
print(f"意图类型: {result['intent_type']}")

# 2. 创建任务
selected = result['enhanced_prompts'][0]
response = requests.post(f'{API_BASE}/tasks', json={
    'goal': selected['prompt'],
    'root_url': 'https://example.edu.cn',
    'config': {'max_depth': 3}
})
task_id = response.json()['task_id']
print(f"任务ID: {task_id}")

# 3. 查询状态
response = requests.get(f'{API_BASE}/tasks/{task_id}')
status = response.json()
print(f"状态: {status['status']}")

# 4. 获取结果
response = requests.get(f'{API_BASE}/tasks/{task_id}/results')
results = response.json()
print(f"找到 {results['total']} 条数据")
```

### JavaScript/Fetch 示例

```javascript
const API_BASE = 'http://localhost:8000/api/v1';

// 1. 意图识别
const analyzeIntent = async () => {
    const response = await fetch(`${API_BASE}/intent/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            prompt: '找一下老师的邮箱',
            target_url: 'https://example.edu.cn'
        })
    });
    return await response.json();
};

// 2. 创建任务
const createTask = async (goal, rootUrl) => {
    const response = await fetch(`${API_BASE}/tasks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            goal,
            root_url: rootUrl,
            config: { max_depth: 3 }
        })
    });
    return await response.json();
};

// 3. 查询状态
const getTaskStatus = async (taskId) => {
    const response = await fetch(`${API_BASE}/tasks/${taskId}`);
    return await response.json();
};

// 使用
(async () => {
    const intentResult = await analyzeIntent();
    const selected = intentResult.enhanced_prompts[0];
    const task = await createTask(selected.prompt, 'https://example.edu.cn');
    console.log('任务ID:', task.task_id);
})();
```

---

## ⚠️ 错误处理

所有 API 错误都遵循统一格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": [...]
  }
}
```

### 常见错误码

- `VALIDATION_ERROR` - 请求参数验证失败
- `TASK_NOT_FOUND` - 任务不存在
- `GLM_API_KEY_NOT_CONFIGURED` - GLM API Key 未配置
- `INTENT_ANALYSIS_FAILED` - 意图分析失败
- `TASK_CREATION_FAILED` - 任务创建失败
- `INTERNAL_ERROR` - 服务器内部错误

---

## 🔐 认证（可选）

当前版本未实现认证，如需添加可使用 FastAPI 的依赖注入：

```python
from fastapi import Depends, HTTPException, Header

async def verify_token(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="未提供认证令牌")
    # 验证令牌逻辑
    return True

@router.get("/protected", dependencies=[Depends(verify_token)])
async def protected_route():
    return {"message": "需要认证才能访问"}
```

---

## 📞 技术支持

- 查看文档: `http://localhost:8000/docs`
- 查看项目 README.md
- 查看 QUICKSTART.md