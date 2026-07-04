"""ParserAgent 测试。"""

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

    @pytest.mark.asyncio
    async def test_parse_no_bsr(self, parser):
        """验证没有 BSR 信息时 bsr 和 bsr_category 返回 None。"""
        html = """<html><body>
          <span id="productTitle">No BSR Product</span>
          <span class="a-price-whole">15</span>
          <span class="a-price-symbol">$</span>
        </body></html>"""
        result = await parser.run(html)
        assert result.success is True
        assert result.data["bsr"] is None
        assert result.data["bsr_category"] is None
