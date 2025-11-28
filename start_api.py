#!/usr/bin/env python3
"""
启动 FastAPI 服务器
"""

import uvicorn
import sys
import os

# 添加路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'smart_crawler'))

from smart_crawler.core.config import config

if __name__ == "__main__":
    print("=" * 60)
    print("Smart Crawler API Server")
    print("=" * 60)
    print(f"Host: {config.api_host}")
    print(f"Port: {config.api_port}")
    print(f"Docs: http://{config.api_host}:{config.api_port}/docs")
    print(f"WebSocket: ws://{config.api_host}:{config.api_port}/ws")
    print("=" * 60)
    print()

    uvicorn.run(
        "smart_crawler.api.main:app",
        host=config.api_host,
        port=config.api_port,
        reload=True,
        log_level=config.log_level.lower()
    )