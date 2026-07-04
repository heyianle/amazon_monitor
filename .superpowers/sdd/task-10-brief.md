### Task 10: Orchestrator Agent

**Files:**
- Create: `agents/orchestrator.py`
- Create: `tests/agents/test_orchestrator.py`

**Interfaces:**
- Consumes: ScraperAgent, ParserAgent, AnalyzerAgent, NotifierAgent, StoreService
- Produces: `orchestrator.OrchestratorAgent.run(product_id: int, url: str) -> AgentResult`

- [ ] **Step 1: 鍐欏叆 agents/orchestrator.py**

```python
"""Orchestrator Agent 鈥?缂栨帓閲囬泦宸ヤ綔娴併€?""

import logging

from agents.base import AgentContext, AgentResult, BaseAgent
from agents.scraper import ScraperAgent
from agents.parser import ParserAgent
from agents.analyzer import AnalyzerAgent
from agents.notifier import NotifierAgent
from config import settings

logger = logging.getLogger("amazon_monitor.orchestrator")


class OrchestratorAgent(BaseAgent):
    """缂栨帓瀹屾暣鐨勯噰闆嗘祦绋嬶細Scraper 鈫?Parser 鈫?Analyzer 鈫?Notifier銆?""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self.scraper = ScraperAgent(context)
        self.parser = ParserAgent(context)
        self.analyzer = AnalyzerAgent(context)
        self.notifier = NotifierAgent(context)

    async def run(self, product_id: int, url: str, proxy: dict | None = None) -> AgentResult:
        """鎵ц涓€娆″畬鏁寸殑閲囬泦-瑙ｆ瀽-鍒嗘瀽-閫氱煡娴佺▼銆?""
        logger.info("Starting orchestration for product[%d]: %s", product_id, url)

        # 1. 閲囬泦
        scrape_result = await self._retry_scrape(url, proxy)
        if not scrape_result.success:
            logger.error("Scrape failed for product[%d]: %s", product_id, scrape_result.error)
            return AgentResult(success=False, error=f"Scrape failed: {scrape_result.error}")

        html = scrape_result.data["html"]

        # 2. 瑙ｆ瀽
        parse_result = await self.parser.run(html)
        if not parse_result.success:
            logger.error("Parse failed for product[%d]: %s", product_id, parse_result.error)
            return AgentResult(success=False, error=f"Parse failed: {parse_result.error}")

        new_data = parse_result.data

        # 3. 淇濆瓨蹇収
        store_service = self.context.store_service
        store_service.save_snapshot(product_id, new_data)

        # 4. 鍒嗘瀽鍙樺寲
        analyze_result = await self.analyzer.run(product_id, new_data)
        if not analyze_result.success:
            logger.error("Analyze failed for product[%d]: %s", product_id, analyze_result.error)
            return AgentResult(success=False, error=f"Analyze failed: {analyze_result.error}")

        events = analyze_result.data.get("events", [])

        # 5. 閫氱煡
        if events:
            notify_result = await self.notifier.run(events)
            if notify_result.success:
                # 鏍囪宸查€氱煡
                event_ids = [e.id for e in events if e.id]
                if event_ids:
                    store_service.mark_events_notified(event_ids)

        logger.info(
            "Orchestration complete for product[%d]: %d change(s) detected",
            product_id, len(events),
        )
        return AgentResult(success=True, data={
            "product_id": product_id,
            "changes": len(events),
            "events": [{"type": e.event_type, "field": e.field_name} for e in events],
        })

    async def _retry_scrape(self, url: str, proxy: dict | None = None) -> AgentResult:
        """甯﹂噸璇曠殑閲囬泦锛堟渶澶?max_retries 娆★級銆?""
        max_retries = getattr(
            self.context.config, "max_retries", settings.max_retries
        ) if hasattr(self.context, "config") else settings.max_retries

        for attempt in range(1, max_retries + 1):
            result = await self.scraper.run(url, proxy)
            if result.success:
                return result
            logger.warning("Scrape attempt %d/%d failed: %s", attempt, max_retries, result.error)
        return result
```

- [ ] **Step 2: 鍐欏叆 tests/agents/test_orchestrator.py**

```python
"""OrchestratorAgent 娴嬭瘯銆?""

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
```

- [ ] **Step 3: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_orchestrator.py -v
git add -A
git commit -m "feat: add OrchestratorAgent with retry logic"
```

---
