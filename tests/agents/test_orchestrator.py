"""OrchestratorAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.base import AgentContext, AgentResult
from agents.orchestrator import OrchestratorAgent


@pytest.fixture
def mock_context():
    ctx = MagicMock(spec=AgentContext)
    ctx.store_service = MagicMock()
    ctx.config = MagicMock()
    ctx.config.max_retries = 1
    return ctx


class TestOrchestratorAgent:
    @pytest.mark.asyncio
    async def test_successful_flow(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)

        # Mock sub-agents
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html><body><h1>Test</h1></body></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=True, data={"price": 29.99, "stock_status": "in_stock"}
        ))
        orchestrator.analyzer.run = AsyncMock(return_value=AgentResult(
            success=True, data={"events": [], "is_first": True}
        ))
        orchestrator.notifier.run = AsyncMock(return_value=AgentResult(
            success=True, data={"channels": ["log"]}
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert result.data["changes"] == 0

    @pytest.mark.asyncio
    async def test_scrape_failure(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=False, error="Scrape failed"
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is False
        assert "Scrape failed" in result.error

    @pytest.mark.asyncio
    async def test_parse_failure(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=False, error="Parse error"
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is False
        assert "Parse failed" in result.error

    @pytest.mark.asyncio
    async def test_analyze_failure(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=True, data={"price": 29.99}
        ))
        orchestrator.analyzer.run = AsyncMock(return_value=AgentResult(
            success=False, error="Analyze error"
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is False
        assert "Analyze failed" in result.error

    @pytest.mark.asyncio
    async def test_retry_scrape_on_failure(self, mock_context):
        mock_context.config.max_retries = 3
        orchestrator = OrchestratorAgent(mock_context)

        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=False, error="Temporary failure"
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is False
        assert orchestrator.scraper.run.await_count == 3

    @pytest.mark.asyncio
    async def test_successful_flow_with_notifications(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)

        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=True, data={"price": 19.99, "stock_status": "in_stock"}
        ))

        # Create mock events with ids
        event1 = MagicMock()
        event1.id = 1
        event1.event_type = "price_change"
        event1.field_name = "price"
        event2 = MagicMock()
        event2.id = 2
        event2.event_type = "stock_change"
        event2.field_name = "stock_status"

        orchestrator.analyzer.run = AsyncMock(return_value=AgentResult(
            success=True, data={"events": [event1, event2], "is_first": False, "change_count": 2}
        ))
        orchestrator.notifier.run = AsyncMock(return_value=AgentResult(
            success=True, data={"channels": ["log", "mail"]}
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert result.data["changes"] == 2
        assert len(result.data["events"]) == 2
        mock_context.store_service.mark_events_notified.assert_called_once_with([1, 2])

    @pytest.mark.asyncio
    async def test_snapshot_saved_after_parse(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)

        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=True, data={"price": 29.99, "stock_status": "in_stock"}
        ))
        orchestrator.analyzer.run = AsyncMock(return_value=AgentResult(
            success=True, data={"events": [], "is_first": True}
        ))
        orchestrator.notifier.run = AsyncMock(return_value=AgentResult(
            success=True, data={"channels": ["log"]}
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        mock_context.store_service.save_snapshot.assert_called_once_with(
            1, {"price": 29.99, "stock_status": "in_stock"}
        )
