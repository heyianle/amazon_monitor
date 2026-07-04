### Task 7: Parser Agent

**Files:**
- Create: `agents/parser.py`
- Create: `tests/agents/test_parser.py`
- Create: `tests/agents/fixtures/amazon_product.html`锛堟祴璇曠敤 HTML 鏍蜂緥锛?
**Interfaces:**
- Consumes: 鍘熷 HTML
- Produces: `parser.ParserAgent.run(html: str) -> AgentResult` 杩斿洖缁撴瀯鍖栨暟鎹?dict

- [ ] **Step 1: 鍒涘缓娴嬭瘯 HTML 鍥哄畾鏁版嵁**

```bash
mkdir -p tests/agents/fixtures
```

鍐欏叆 `tests/agents/fixtures/amazon_product.html`:

```html
<html>
<body>
  <span id="productTitle">Test Product Title</span>
  <span class="a-price-whole">29</span>
  <span class="a-price-fraction">99</span>
  <span class="a-price-symbol">$</span>
  <span id="availability" class="a-size-medium a-color-success">In Stock</span>
  <span id="acrPopover">4.5 out of 5</span>
  <span id="acrCustomerReviewText">1,234 ratings</span>
  <i class="a-icon a-icon-premium">Prime</i>
  <div id="detailBullets">
    <li><b>Best Sellers Rank:</b> #12,345 in Electronics (<a>See Top 100</a>)</li>
  </div>
</body>
</html>
```

- [ ] **Step 2: 鍐欏叆 agents/parser.py**

```python
"""Parser Agent 鈥?浠庝簹椹€婇〉闈?HTML 涓彁鍙栫粨鏋勫寲鏁版嵁銆?""

import re
from typing import Optional

from agents.base import AgentResult, BaseAgent


class ParserAgent(BaseAgent):
    """浠庝簹椹€婇〉闈?HTML 鎻愬彇缁撴瀯鍖栧晢鍝佹暟鎹€?""

    async def run(self, html: str) -> AgentResult:
        """瑙ｆ瀽 HTML锛岃繑鍥炵粨鏋勫寲鏁版嵁銆?""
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
        # 灏濊瘯 .a-price-whole + .a-price-fraction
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
            symbol_map = {"$": "USD", "楼": "JPY", "鈧?: "EUR", "拢": "GBP", "C$": "CAD"}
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
            r'(\d+\.?\d*)\s*out\s*of\s*5\s*stars?',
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
```

- [ ] **Step 3: 鍐欏叆 tests/agents/test_parser.py**

```python
"""ParserAgent 娴嬭瘯銆?""

import pytest
from unittest.mock import MagicMock

from agents.base import AgentContext
from agents.parser import ParserAgent


@pytest.fixture
def sample_html():
    with open("tests/agents/fixtures/amazon_product.html", "r", encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def parser():
    context = MagicMock(spec=AgentContext)
    return ParserAgent(context)


class TestParserAgent:
    @pytest.mark.asyncio
    async def test_parse_title(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.success is True
        assert result.data["title"] == "Test Product Title"

    @pytest.mark.asyncio
    async def test_parse_price(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["price"] == 29.99

    @pytest.mark.asyncio
    async def test_parse_currency(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["currency"] == "USD"

    @pytest.mark.asyncio
    async def test_parse_stock(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["stock_status"] == "in_stock"

    @pytest.mark.asyncio
    async def test_parse_rating(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["rating"] == 4.5

    @pytest.mark.asyncio
    async def test_parse_review_count(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["review_count"] == 1234

    @pytest.mark.asyncio
    async def test_parse_bsr(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["bsr"] == 12345

    @pytest.mark.asyncio
    async def test_parse_bsr_category(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert "Electronics" in result.data["bsr_category"]

    @pytest.mark.asyncio
    async def test_parse_empty_html(self, parser):
        result = await parser.run("<html></html>")
        assert result.success is True
        assert result.data["title"] is None
        assert result.data["price"] is None
```

- [ ] **Step 4: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_parser.py -v
git add -A
git commit -m "feat: add ParserAgent with HTML extraction"
```

---
