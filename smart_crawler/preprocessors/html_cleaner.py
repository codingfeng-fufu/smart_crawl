# ==================== preprocessors/html_cleaner.py ====================

import re
from typing import List
from bs4 import BeautifulSoup, Comment
from urllib.parse import urljoin, urlparse

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.types import CleanedPage, Link

class HTMLPreprocessor:
    """
    HTML 预处理器

    职责：清洗 HTML，提取结构化内容
    """

    def __init__(self, context_chars: int = 50):
        self.context_chars = context_chars
        self.remove_tags = ['script', 'style', 'noscript', 'iframe', 'svg']

    def process(self, html: str, url: str) -> CleanedPage:
        """处理 HTML，返回清洗后的页面"""
        soup = BeautifulSoup(html, 'html.parser')

        # 移除无用标签
        for tag in self.remove_tags:
            for element in soup.find_all(tag):
                element.decompose()

        # 移除注释
        for comment in soup.find_all(string=lambda t: isinstance(t, Comment)):
            comment.extract()

        # 提取标题
        title = self._extract_title(soup)

        # 提取链接
        links = self._extract_links(soup, url)

        # 提取文本内容
        text_content = self._extract_text(soup)

        return CleanedPage(
            url=url,
            title=title,
            text_content=text_content,
            links=links,
            raw_html=html
        )

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取页面标题"""
        if soup.title and soup.title.string:
            return soup.title.string.strip()

        h1 = soup.find('h1')
        if h1:
            return h1.get_text(strip=True)

        return ""

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Link]:
        """提取所有链接"""
        links = []

        for a in soup.find_all('a', href=True):
            href = a['href']

            # 跳过无效链接
            if href.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
                continue

            # 转换为绝对 URL
            absolute_url = urljoin(base_url, href)

            # 获取锚文本
            anchor_text = a.get_text(strip=True)
            if not anchor_text:
                anchor_text = a.get('title', '') or href

            # 获取上下文
            context = self._get_context(a)

            links.append(Link(
                url=absolute_url,
                anchor_text=anchor_text,
                context=context
            ))

        return links

    def _get_context(self, element) -> str:
        """获取元素周围的上下文文本"""
        parent = element.parent
        if not parent:
            return ""

        text = parent.get_text(strip=True)
        return text[:self.context_chars * 2]

    def _extract_text(self, soup: BeautifulSoup) -> str:
        """提取页面纯文本"""
        text = soup.get_text(separator='\n', strip=True)
        # 合并多个空行
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text