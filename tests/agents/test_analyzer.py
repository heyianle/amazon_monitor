"""AnalyzerAgent 测试。"""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.analyzer import AnalyzerAgent
from agents.base import AgentContext, AgentResult
from models.tables import ProductSnapshot, ChangeEvent


@pytest.fixture
def mock_service():
    service = MagicMock()
    service.get_latest_snapshot = MagicMock()
    service.save_change_event = MagicMock()
    return service


@pytest.fixture
def analyzer(mock_service):
    context = MagicMock(spec=AgentContext)
    context.store_service = mock_service
    return AnalyzerAgent(context)


class TestAnalyzerAgent:
    @pytest.mark.asyncio
    async def test_first_snapshot_no_events(self, analyzer, mock_service):
        mock_service.get_latest_snapshot.return_value = None
        result = await analyzer.run(1, {"price": 29.99, "stock_status": "in_stock"})
        assert result.success is True
        assert len(result.data["events"]) == 0
        assert result.data["is_first"] is True

    @pytest.mark.asyncio
    async def test_price_increase_detected(self, analyzer, mock_service):
        old_snapshot = MagicMock(spec=ProductSnapshot)
        old_snapshot.price = Decimal("19.99")
        old_snapshot.stock_status = "in_stock"
        old_snapshot.bsr = 100
        old_snapshot.rating = Decimal("4.0")
        old_snapshot.review_count = 100
        old_snapshot.title = "Old Title"
        mock_service.get_latest_snapshot.return_value = old_snapshot

        result = await analyzer.run(1, {
            "price": 29.99,
            "stock_status": "in_stock",
            "bsr": 100,
            "rating": 4.0,
            "review_count": 100,
            "title": "Old Title",
        })
        assert result.success is True
        assert len(result.data["events"]) == 1
        assert result.data["events"][0].event_type == "price_change"
        assert mock_service.save_change_event.called

    @pytest.mark.asyncio
    async def test_no_changes(self, analyzer, mock_service):
        old_snapshot = MagicMock(spec=ProductSnapshot)
        old_snapshot.price = Decimal("29.99")
        old_snapshot.stock_status = "in_stock"
        old_snapshot.bsr = 100
        old_snapshot.rating = Decimal("4.0")
        old_snapshot.review_count = 100
        old_snapshot.title = "Same Title"
        mock_service.get_latest_snapshot.return_value = old_snapshot

        result = await analyzer.run(1, {
            "price": 29.99,
            "stock_status": "in_stock",
            "bsr": 100,
            "rating": 4.0,
            "review_count": 100,
            "title": "Same Title",
        })
        assert result.success is True
        assert len(result.data["events"]) == 0
