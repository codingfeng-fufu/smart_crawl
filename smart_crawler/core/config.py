"""Configuration management for Smart Crawler"""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class Config:
    """全局配置"""

    # GLM API 配置
    glm_api_key: Optional[str] = None
    glm_model: str = "glm-4"
    glm_timeout: int = 60
    glm_max_retries: int = 3

    # Socket 服务器配置
    socket_host: str = "0.0.0.0"
    socket_port: int = 9527
    socket_buffer_size: int = 4096

    # FastAPI 配置
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 1

    # 爬虫配置
    default_user_agent: str = "SmartCrawler/1.0"
    default_timeout_per_page: int = 30
    default_request_delay: int = 1000

    # 存储配置
    results_directory: str = "./results"
    logs_directory: str = "./logs"

    # 日志配置
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # 安全限制
    max_url_length: int = 2048
    max_content_length: int = 10 * 1024 * 1024  # 10MB
    max_download_time: int = 300  # 5分钟

    @classmethod
    def from_env(cls) -> 'Config':
        """从环境变量加载配置"""
        return cls(
            glm_api_key=os.getenv("GLM_API_KEY"),
            socket_host=os.getenv("SOCKET_HOST", "0.0.0.0"),
            socket_port=int(os.getenv("SOCKET_PORT", "9527")),
            api_host=os.getenv("API_HOST", "0.0.0.0"),
            api_port=int(os.getenv("API_PORT", "8000")),
            results_directory=os.getenv("RESULTS_DIR", "./results"),
            logs_directory=os.getenv("LOGS_DIR", "./logs"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )

# 全局配置实例
config = Config.from_env()