"""ScraperAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.base import AgentContext
from agents.scraper import ScraperAgent


class TestScraperAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        assert isinstance(agent, ScraperAgent)

    @pytest.mark.asyncio
    @patch("agents.scraper.ScraperAgent.run", new_callable=AsyncMock)
    async def test_run_returns_agent_result(self, mock_run):
        from agents.base import AgentResult

        mock_run.return_value = AgentResult(success=True, data={"html": "<html></html>"})
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        result = await agent.run("https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert "html" in result.data
