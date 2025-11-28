# ==================== network/socket_server.py ====================

import socket
import threading
import logging
from typing import Dict, Callable, Optional

from .protocol import Message, MessageType

logger = logging.getLogger(__name__)

class ClientConnection:
    """客户端连接封装"""

    def __init__(self, sock: socket.socket, addr: tuple):
        self.socket = sock
        self.address = addr
        self.subscribed_tasks: set = set()
        self.is_alive = True
        self._lock = threading.Lock()

    def send_message(self, message: Message) -> bool:
        """发送消息到客户端"""
        with self._lock:
            try:
                self.socket.sendall(message.encode())
                return True
            except Exception as e:
                logger.error(f"发送消息失败: {e}")
                self.is_alive = False
                return False

    def receive_message(self) -> Message:
        """接收客户端消息"""
        return Message.read_from_socket(self.socket)

    def close(self):
        """关闭连接"""
        self.is_alive = False
        try:
            self.socket.close()
        except:
            pass

class CrawlerSocketServer:
    """
    爬虫 Socket 服务器

    职责：
    1. 管理客户端 TCP 连接
    2. 接收和解析请求消息
    3. 分发请求到对应处理器
    4. 向客户端推送实时进度
    """

    def __init__(self, host: str = '0.0.0.0', port: int = 9527):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.clients: Dict[str, ClientConnection] = {}
        self.handlers: Dict[MessageType, Callable] = {}
        self.running = False
        self._lock = threading.Lock()

    def register_handler(self, msg_type: MessageType, handler: Callable):
        """注册消息处理器"""
        self.handlers[msg_type] = handler

    def start(self):
        """启动服务器"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True

        logger.info(f"Socket 服务器启动: {self.host}:{self.port}")

        # 启动接受连接的线程
        accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        accept_thread.start()

    def stop(self):
        """停止服务器"""
        self.running = False
        for client in self.clients.values():
            client.close()
        if self.server_socket:
            self.server_socket.close()

    def _accept_loop(self):
        """接受新连接的循环"""
        while self.running:
            try:
                client_socket, addr = self.server_socket.accept()
                logger.info(f"新连接: {addr}")

                connection = ClientConnection(client_socket, addr)
                addr_key = f"{addr[0]}:{addr[1]}"

                with self._lock:
                    self.clients[addr_key] = connection

                # 为每个客户端启动处理线程
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(connection, addr_key),
                    daemon=True
                )
                client_thread.start()

            except Exception as e:
                if self.running:
                    logger.error(f"接受连接失败: {e}")

    def _handle_client(self, connection: ClientConnection, addr_key: str):
        """处理单个客户端的消息"""
        try:
            while connection.is_alive and self.running:
                try:
                    message = connection.receive_message()
                    self._dispatch_message(connection, message)
                except ConnectionError:
                    break
                except Exception as e:
                    logger.error(f"处理消息失败: {e}")
                    error_msg = Message(
                        msg_type=MessageType.ERROR,
                        payload={"error": str(e)}
                    )
                    connection.send_message(error_msg)
        finally:
            with self._lock:
                self.clients.pop(addr_key, None)
            connection.close()
            logger.info(f"连接断开: {addr_key}")

    def _dispatch_message(self, connection: ClientConnection, message: Message):
        """分发消息到对应处理器"""
        handler = self.handlers.get(message.msg_type)
        if handler:
            response = handler(message.payload, connection)
            if response:
                connection.send_message(response)
        else:
            logger.warning(f"未注册的消息类型: {message.msg_type}")

    def broadcast_to_task(self, task_id: str, message: Message):
        """向订阅了特定任务的客户端广播消息"""
        with self._lock:
            for connection in self.clients.values():
                if task_id in connection.subscribed_tasks:
                    connection.send_message(message)

    def notify_progress(self, task_id: str, progress: dict):
        """通知任务进度"""
        message = Message(
            msg_type=MessageType.TASK_PROGRESS,
            payload={"task_id": task_id, "progress": progress}
        )
        self.broadcast_to_task(task_id, message)

    def notify_item_found(self, task_id: str, item: dict):
        """通知发现新数据"""
        message = Message(
            msg_type=MessageType.ITEM_FOUND,
            payload={"task_id": task_id, "item": item}
        )
        self.broadcast_to_task(task_id, message)

    def notify_completed(self, task_id: str, result: dict):
        """通知任务完成"""
        message = Message(
            msg_type=MessageType.TASK_COMPLETED,
            payload={"task_id": task_id, "result": result}
        )
        self.broadcast_to_task(task_id, message)