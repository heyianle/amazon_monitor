"""Orchestrator Agent — 编排采集工作流。"""

import logging

from agents.base import AgentContext, AgentResult, BaseAgent
from agents.scraper import ScraperAgent
from agents.parser import ParserAgent
from agents.analyzer import AnalyzerAgent
from agents.notifier import NotifierAgent
from config import settings

logger = logging.getLogger("amazon_monitor.orchestrator")


class OrchestratorAgent(BaseAgent):
    """编排完整的采集流程：Scraper → Parser → Analyzer → Notifier。"""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self.scraper = ScraperAgent(context)
        self.parser = ParserAgent(context)
        self.analyzer = AnalyzerAgent(context)
        self.notifier = NotifierAgent(context)

    async def run(self, product_id: int, url: str, proxy: dict | None = None) -> AgentResult:
        """执行一次完整的采集-解析-分析-通知流程。"""
        logger.info("Starting orchestration for product[%d]: %s", product_id, url)

        # 1. 采集
        scrape_result = await self._retry_scrape(url, proxy)
        if not scrape_result.success:
            logger.error("Scrape failed for product[%d]: %s", product_id, scrape_result.error)
            return AgentResult(success=False, error=f"Scrape failed: {scrape_result.error}")

        html = scrape_result.data["html"]

        # 2. 解析
        parse_result = await self.parser.run(html)
        if not parse_result.success:
            logger.error("Parse failed for product[%d]: %s", product_id, parse_result.error)
            return AgentResult(success=False, error=f"Parse failed: {parse_result.error}")

        new_data = parse_result.data

        # 3. 保存快照
        store_service = self.context.store_service
        store_service.save_snapshot(product_id, new_data)

        # 4. 分析变化
        analyze_result = await self.analyzer.run(product_id, new_data)
        if not analyze_result.success:
            logger.error("Analyze failed for product[%d]: %s", product_id, analyze_result.error)
            return AgentResult(success=False, error=f"Analyze failed: {analyze_result.error}")

        events = analyze_result.data.get("events", [])

        # 5. 通知
        if events:
            notify_result = await self.notifier.run(events)
            if notify_result.success:
                # 标记已通知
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
        """带重试的采集（最多 max_retries 次）。"""
        max_retries = getattr(
            self.context.config, "max_retries", settings.max_retries
        ) if hasattr(self.context, "config") else settings.max_retries

        for attempt in range(1, max_retries + 1):
            result = await self.scraper.run(url, proxy)
            if result.success:
                return result
            logger.warning("Scrape attempt %d/%d failed: %s", attempt, max_retries, result.error)
        return result
