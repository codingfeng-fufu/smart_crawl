# ==================== network/socket_fetcher.py ====================

import socket
import ssl
from urllib.parse import urlparse
from dataclasses import dataclass
from typing import Optional, Dict

@dataclass
class FetchResult:
    """获取结果"""
    url: str
    status_code: int
    headers: Dict[str, str]
    body: str
    error: Optional[str] = None

class SocketHttpFetcher:
    """
    基于原始 Socket 的 HTTP 获取器

    为体现计网课设要求，使用原始 Socket 实现 HTTP 协议
    """

    def __init__(self, timeout: int = 30, user_agent: str = None):
        self.timeout = timeout
        self.user_agent = user_agent or "SmartCrawler/1.0"

    def fetch(self, url: str) -> FetchResult:
        """
        获取网页内容

        手动实现 HTTP/1.1 协议:
        1. 解析 URL
        2. 建立 TCP 连接 (HTTPS 则包装 SSL)
        3. 发送 HTTP 请求
        4. 接收并解析 HTTP 响应
        """
        try:
            # 1. 解析 URL
            parsed = urlparse(url)
            host = parsed.hostname
            port = parsed.port or (443 if parsed.scheme == 'https' else 80)
            path = parsed.path or '/'
            if parsed.query:
                path += '?' + parsed.query

            # 2. 建立 TCP 连接
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)

            # 3. 如果是 HTTPS，包装 SSL
            if parsed.scheme == 'https':
                context = ssl.create_default_context()
                sock = context.wrap_socket(sock, server_hostname=host)

            sock.connect((host, port))

            # 4. 构造并发送 HTTP 请求
            request = self._build_request(host, path)
            sock.sendall(request.encode('utf-8'))

            # 5. 接收响应
            response = self._receive_response(sock)

            # 6. 解析响应
            status_code, headers, body = self._parse_response(response)

            sock.close()

            return FetchResult(
                url=url,
                status_code=status_code,
                headers=headers,
                body=body
            )

        except Exception as e:
            return FetchResult(
                url=url,
                status_code=0,
                headers={},
                body='',
                error=str(e)
            )

    def _build_request(self, host: str, path: str) -> str:
        """构造 HTTP 请求"""
        lines = [
            f"GET {path} HTTP/1.1",
            f"Host: {host}",
            f"User-Agent: {self.user_agent}",
            "Accept: text/html,application/xhtml+xml,*/*;q=0.8",
            "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding: identity",
            "Connection: close",
            "",
            ""
        ]
        return "\r\n".join(lines)

    def _receive_response(self, sock: socket.socket) -> bytes:
        """接收完整的 HTTP 响应"""
        response = b''
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                response += chunk
            except socket.timeout:
                break
        return response

    def _parse_response(self, response: bytes) -> tuple:
        """解析 HTTP 响应"""
        # 分离头部和正文
        header_end = response.find(b'\r\n\r\n')
        if header_end == -1:
            raise ValueError("无效的 HTTP 响应")

        header_bytes = response[:header_end]
        body_bytes = response[header_end + 4:]

        # 解析状态行和头部
        header_text = header_bytes.decode('utf-8', errors='ignore')
        lines = header_text.split('\r\n')

        # 状态行: HTTP/1.1 200 OK
        status_line = lines[0]
        parts = status_line.split(' ', 2)
        status_code = int(parts[1]) if len(parts) > 1 else 0

        # 解析头部字段
        headers = {}
        for line in lines[1:]:
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip().lower()] = value.strip()

        # 处理 chunked 编码
        if headers.get('transfer-encoding') == 'chunked':
            body_bytes = self._decode_chunked(body_bytes)

        # 解码正文
        charset = self._get_charset(headers)
        body = body_bytes.decode(charset, errors='ignore')

        return status_code, headers, body

    def _decode_chunked(self, data: bytes) -> bytes:
        """解码 chunked 传输编码"""
        result = b''
        while data:
            line_end = data.find(b'\r\n')
            if line_end == -1:
                break

            size_str = data[:line_end].decode('ascii')
            chunk_size = int(size_str.split(';')[0], 16)

            if chunk_size == 0:
                break

            chunk_start = line_end + 2
            chunk_end = chunk_start + chunk_size
            result += data[chunk_start:chunk_end]
            data = data[chunk_end + 2:]

        return result

    def _get_charset(self, headers: dict) -> str:
        """从 Content-Type 获取字符集"""
        content_type = headers.get('content-type', '')
        if 'charset=' in content_type:
            charset = content_type.split('charset=')[-1].split(';')[0].strip()
            return charset
        return 'utf-8'