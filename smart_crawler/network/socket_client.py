# ==================== network/socket_client.py ====================

import socket
import threading
import uuid
from typing import Callable, Optional, Dict, Any

from .protocol import Message, MessageType

class CrawlerSocketClient:
    """
    爬虫 Socket 客户端

    用法:
        client = CrawlerSocketClient('localhost', 9527)
        client.connect()

        # 意图识别
        result = client.analyze_intent("找一下老师的邮箱")

        # 选择候选
        selected = result['enhanced_prompts'][0]

        # 创建任务
        task_id = client.create_task(
            goal=selected['prompt'],
            root_url="https://example.edu.cn"
        )

        # 注册回调
        client.on_progress(lambda p: print(f"进度: {p}"))

        # 等待完成
        result = client.wait_for_result(task_id)
    """

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self._callbacks: Dict[str, list] = {
            'progress': [],
            'item_found': [],
            'completed': [],
            'error': []
        }
        self._pending_responses: Dict[str, dict] = {}
        self._response_events: Dict[str, threading.Event] = {}
        self._lock = threading.Lock()
        self._recv_thread: Optional[threading.Thread] = None

    def connect(self):
        """建立连接"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))
        self.connected = True

        # 启动接收线程
        self._recv_thread = threading.Thread(
            target=self._receive_loop,
            daemon=True
        )
        self._recv_thread.start()

    def disconnect(self):
        """断开连接"""
        self.connected = False
        if self.socket:
            self.socket.close()

    # ===== 回调注册 =====

    def on_progress(self, callback: Callable):
        self._callbacks['progress'].append(callback)

    def on_item_found(self, callback: Callable):
        self._callbacks['item_found'].append(callback)

    def on_completed(self, callback: Callable):
        self._callbacks['completed'].append(callback)

    def on_error(self, callback: Callable):
        self._callbacks['error'].append(callback)

    # ===== 意图识别 =====

    def analyze_intent(
        self,
        prompt: str,
        target_url: str = None
    ) -> dict:
        """分析用户意图"""
        return self._send_and_wait(
            MessageType.INTENT_ANALYZE,
            {"prompt": prompt, "target_url": target_url}
        )

    def select_intent(self, selected_prompt: str, schema: dict = None) -> dict:
        """选择候选 Prompt"""
        return self._send_and_wait(
            MessageType.INTENT_SELECT,
            {"selected_prompt": selected_prompt, "schema": schema}
        )

    def confirm_intent(self, prompt: str, schema: dict) -> dict:
        """确认最终 Prompt"""
        return self._send_and_wait(
            MessageType.INTENT_CONFIRM,
            {"prompt": prompt, "schema": schema}
        )

    # ===== 任务管理 =====

    def create_task(
        self,
        goal: str,
        root_url: str,
        config: dict = None
    ) -> str:
        """创建爬取任务"""
        response = self._send_and_wait(
            MessageType.TASK_CREATE,
            {"goal": goal, "root_url": root_url, "config": config or {}}
        )
        return response.get("task_id")

    def query_task(self, task_id: str) -> dict:
        """查询任务状态"""
        return self._send_and_wait(
            MessageType.TASK_QUERY,
            {"task_id": task_id}
        )

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        response = self._send_and_wait(
            MessageType.TASK_CANCEL,
            {"task_id": task_id}
        )
        return response.get("success", False)

    def get_result(self, task_id: str) -> dict:
        """获取任务结果"""
        return self._send_and_wait(
            MessageType.TASK_RESULT,
            {"task_id": task_id}
        )

    def wait_for_result(self, task_id: str, timeout: int = 600) -> dict:
        """阻塞等待任务完成并返回结果"""
        event = threading.Event()
        result = {}

        def on_complete(data):
            if data.get("task_id") == task_id:
                result.update(data)
                event.set()

        self.on_completed(on_complete)

        if event.wait(timeout):
            return result
        else:
            raise TimeoutError(f"任务 {task_id} 超时")

    # ===== 内部方法 =====

    def _send_and_wait(
        self,
        msg_type: MessageType,
        payload: dict,
        timeout: int = 30
    ) -> dict:
        """发送消息并等待响应"""
        request_id = str(uuid.uuid4())
        payload["_request_id"] = request_id

        event = threading.Event()
        with self._lock:
            self._response_events[request_id] = event

        message = Message(msg_type=msg_type, payload=payload)
        self.socket.sendall(message.encode())

        if event.wait(timeout=timeout):
            with self._lock:
                return self._pending_responses.pop(request_id, {})
        else:
            raise TimeoutError("请求超时")

    def _receive_loop(self):
        """接收消息循环"""
        while self.connected:
            try:
                message = Message.read_from_socket(self.socket)
                self._handle_message(message)
            except Exception as e:
                if self.connected:
                    for cb in self._callbacks['error']:
                        cb({"error": str(e)})
                break

    def _handle_message(self, message: Message):
        """处理接收到的消息"""
        payload = message.payload

        # 检查是否是响应消息
        request_id = payload.get("_request_id")
        if request_id:
            with self._lock:
                self._pending_responses[request_id] = payload
                event = self._response_events.pop(request_id, None)
                if event:
                    event.set()
            return

        # 处理推送消息
        callbacks_map = {
            MessageType.TASK_PROGRESS: 'progress',
            MessageType.ITEM_FOUND: 'item_found',
            MessageType.TASK_COMPLETED: 'completed',
            MessageType.ERROR: 'error'
        }

        callback_key = callbacks_map.get(message.msg_type)
        if callback_key:
            for cb in self._callbacks[callback_key]:
                cb(payload)