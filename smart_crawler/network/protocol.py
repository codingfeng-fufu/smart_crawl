# ==================== network/protocol.py ====================

import struct
import json
from dataclasses import dataclass
from typing import Any
from enum import Enum

class MessageType(Enum):
    """消息类型枚举"""

    # ===== 客户端 -> 服务端 =====
    # 意图识别
    INTENT_ANALYZE = 0x01       # 请求意图分析
    INTENT_SELECT = 0x02        # 用户选择候选
    INTENT_CONFIRM = 0x03       # 确认最终 Prompt

    # 任务管理
    TASK_CREATE = 0x11          # 创建任务
    TASK_QUERY = 0x12           # 查询状态
    TASK_CANCEL = 0x13          # 取消任务
    TASK_RESULT = 0x14          # 获取结果

    # 通用
    HEARTBEAT = 0x20            # 心跳包

    # ===== 服务端 -> 客户端 =====
    # 意图识别响应
    INTENT_RESULT = 0x31        # 意图分析结果
    INTENT_CONFIRMED = 0x32     # 确认成功

    # 任务响应
    TASK_CREATED = 0x41         # 任务已创建
    TASK_STATUS = 0x42          # 状态响应
    TASK_PROGRESS = 0x43        # 进度推送
    TASK_COMPLETED = 0x44       # 任务完成
    TASK_FAILED = 0x45          # 任务失败
    ITEM_FOUND = 0x46           # 发现新数据

    # 通用响应
    ERROR = 0xFF                # 错误响应

@dataclass
class Message:
    """协议消息"""
    msg_type: MessageType
    payload: dict

    MAGIC = 0xCAFE
    VERSION = 0x01
    HEADER_SIZE = 8  # 2 (magic) + 1 (version) + 1 (type) + 4 (length)

    def encode(self) -> bytes:
        """编码为字节流"""
        payload_bytes = json.dumps(
            self.payload,
            ensure_ascii=False
        ).encode('utf-8')

        header = struct.pack(
            '>HBBI',  # big-endian: ushort, ubyte, ubyte, uint
            self.MAGIC,
            self.VERSION,
            self.msg_type.value,
            len(payload_bytes)
        )
        return header + payload_bytes

    @classmethod
    def decode(cls, data: bytes) -> 'Message':
        """从字节流解码"""
        if len(data) < cls.HEADER_SIZE:
            raise ValueError("数据长度不足")

        magic, version, msg_type, length = struct.unpack(
            '>HBBI',
            data[:cls.HEADER_SIZE]
        )

        if magic != cls.MAGIC:
            raise ValueError(f"无效的魔数: {magic:#x}")
        if version != cls.VERSION:
            raise ValueError(f"不支持的版本: {version}")

        payload_bytes = data[cls.HEADER_SIZE:cls.HEADER_SIZE + length]
        payload = json.loads(payload_bytes.decode('utf-8'))

        return cls(
            msg_type=MessageType(msg_type),
            payload=payload
        )

    @classmethod
    def read_from_socket(cls, sock) -> 'Message':
        """从 socket 读取完整消息"""
        # 读取头部
        header = cls._recv_exact(sock, cls.HEADER_SIZE)
        magic, version, msg_type, length = struct.unpack('>HBBI', header)

        if magic != cls.MAGIC:
            raise ValueError(f"无效的魔数: {magic:#x}")

        # 读取消息体
        payload_bytes = cls._recv_exact(sock, length)
        payload = json.loads(payload_bytes.decode('utf-8'))

        return cls(msg_type=MessageType(msg_type), payload=payload)

    @staticmethod
    def _recv_exact(sock, n: int) -> bytes:
        """精确接收 n 字节"""
        data = b''
        while len(data) < n:
            chunk = sock.recv(n - len(data))
            if not chunk:
                raise ConnectionError("连接已关闭")
            data += chunk
        return data