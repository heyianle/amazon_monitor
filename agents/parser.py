"""Parser Agent — 从亚马逊页面 HTML 中提取结构化数据。"""

import re
from typing import Optional

from agents.base import AgentResult, BaseAgent


class ParserAgent(BaseAgent):
    """从亚马逊页面 HTML 提取结构化商品数据。"""

    async def run(self, html: str) -> AgentResult:
        """解析 HTML，返回结构化数据。"""
        try:
            data = self._parse(html)
            return AgentResult(success=True, data=data)
        except Exception as e:
            return AgentResult(success=False, error=str(e))

    def _parse(self, html: str) -> dict:
        return {
            "title": self._extract_title(html),
            "price": self._extract_price(html),
            "currency": self._extract_currency(html),
            "stock_status": self._extract_stock_status(html),
            "rating": self._extract_rating(html),
            "review_count": self._extract_review_count(html),
            "bsr": self._extract_bsr(html),
            "bsr_category": self._extract_bsr_category(html),
        }

    def _extract_title(self, html: str) -> Optional[str]:
        match = re.search(
            r'<span[^>]*id="productTitle"[^>]*>(.*?)</span>',
            html, re.DOTALL | re.IGNORECASE
        )
        if match:
            return match.group(1).strip()
        return None

    def _extract_price(self, html: str) -> Optional[float]:
        # 尝试 .a-price-whole + .a-price-fraction
        whole = re.search(
            r'<span[^>]*class="[^"]*a-price-whole[^"]*"[^>]*>(\d+[\d,.]*)</span>',
            html
        )
        fraction = re.search(
            r'<span[^>]*class="[^"]*a-price-fraction[^"]*"[^>]*>(\d+)</span>',
            html
        )
        if whole:
            price_str = whole.group(1).replace(",", "")
            if fraction:
                price_str += "." + fraction.group(1)
            try:
                return float(price_str)
            except ValueError:
                return None
        return None

    def _extract_currency(self, html: str) -> Optional[str]:
        match = re.search(
            r'<span[^>]*class="[^"]*a-price-symbol[^"]*"[^>]*>(.)</span>',
            html
        )
        if match:
            symbol = match.group(1)
            symbol_map = {"$": "USD", "¥": "JPY", "€": "EUR", "£": "GBP", "C$": "CAD"}
            return symbol_map.get(symbol, symbol)
        return None

    def _extract_stock_status(self, html: str) -> Optional[str]:
        if "In Stock" in html or "in stock" in html.lower():
            return "in_stock"
        if "out of stock" in html.lower() or "currently unavailable" in html.lower():
            return "out_of_stock"
        return None

    def _extract_rating(self, html: str) -> Optional[float]:
        match = re.search(
            r'(\d+\.?\d*)\s*out\s*of\s*5\b',
            html, re.IGNORECASE
        )
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None

    def _extract_review_count(self, html: str) -> Optional[int]:
        match = re.search(
            r'<span[^>]*id="acrCustomerReviewText"[^>]*>([\d,]+)\s*(?:ratings?|ratings)',
            html, re.IGNORECASE
        )
        if match:
            try:
                return int(match.group(1).replace(",", ""))
            except ValueError:
                return None
        return None

    def _extract_bsr(self, html: str) -> Optional[int]:
        match = re.search(
            r'#([\d,]+)\s+in\s+',
            html
        )
        if match:
            try:
                return int(match.group(1).replace(",", ""))
            except ValueError:
                return None
        return None

    def _extract_bsr_category(self, html: str) -> Optional[str]:
        match = re.search(
            r'#[\d,]+\s+in\s+([^<]+)',
            html
        )
        if match:
            return match.group(1).strip()
        return None
