"""Custom exceptions for Smart Crawler"""

class SmartCrawlerError(Exception):
    """Base exception for Smart Crawler"""
    def __init__(self, message: str, error_code: str = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code

class ValidationError(SmartCrawlerError):
    """参数验证失败"""
    def __init__(self, field: str, message: str):
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field

class APIError(SmartCrawlerError):
    """API相关错误"""
    pass

class LLMError(SmartCrawlerError):
    """LLM服务错误"""
    def __init__(self, message: str = "LLM服务异常", error_code: str = "LLM_ERROR"):
        super().__init__(message, error_code)

class SocketError(SmartCrawlerError):
    """Socket通信错误"""
    def __init__(self, message: str = "Socket通信异常", error_code: str = "SOCKET_ERROR"):
        super().__init__(message, error_code)

class TaskError(SmartCrawlerError):
    """任务执行错误"""
    pass

class ConfigError(SmartCrawlerError):
    """配置错误"""
    def __init__(self, message: str = "配置错误"):
        super().__init__(message, "CONFIG_ERROR")

class RateLimitedError(SmartCrawlerError):
    """请求频率超限"""
    def __init__(self, message: str = "请求频率超限"):
        super().__init__(message, "RATE_LIMITED")

class TimeoutError(SmartCrawlerError):
    """超时错误"""
    def __init__(self, message: str = "请求超时"):
        super().__init__(message, "TIMEOUT")