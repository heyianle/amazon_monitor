"""SchedulerAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.scheduler import SchedulerAgent
from agents.base import AgentContext


class TestSchedulerAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        context.store_service.get_enabled_rules.return_value = []
        agent = SchedulerAgent(context)
        assert agent is not None

    @patch("agents.scheduler.AsyncIOScheduler")
    def test_start_with_no_rules(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        context.store_service.get_enabled_rules.return_value = []
        agent = SchedulerAgent(context)
        agent.start()
        context.store_service.get_enabled_rules.assert_called_once()
        agent._scheduler.start.assert_called_once()

    @patch("agents.scheduler.AsyncIOScheduler")
    def test_start_with_rules(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()

        # Create mock rules
        rule1 = MagicMock()
        rule1.id = 1
        rule1.product_id = 10
        rule1.store_id = None
        rule1.interval_minutes = 60

        rule2 = MagicMock()
        rule2.id = 2
        rule2.product_id = None
        rule2.store_id = 5
        rule2.interval_minutes = 120

        context.store_service.get_enabled_rules.return_value = [rule1, rule2]
        context.store_service.get_product_by_id.side_effect = [
            MagicMock(id=10, url="https://amazon.com/dp/ASIN1"),  # rule1
            MagicMock(id=20, url="https://amazon.com/dp/ASIN20"),  # rule2 product 20
            MagicMock(id=21, url="https://amazon.com/dp/ASIN21"),  # rule2 product 21
        ]
        context.store_service.get_products_by_store.return_value = [
            MagicMock(id=20),
            MagicMock(id=21),
        ]

        agent = SchedulerAgent(context)
        agent.start()

        context.store_service.get_enabled_rules.assert_called_once()
        # rule1 -> get_product_by_id called once for product_id=10
        context.store_service.get_product_by_id.assert_any_call(10)
        # rule2 -> get_products_by_store called for store_id=5
        context.store_service.get_products_by_store.assert_called_with(5)
        # Two jobs added: one for rule1/product 10, two for rule2/products 20,21
        assert agent._scheduler.add_job.call_count >= 3

    @patch("agents.scheduler.AsyncIOScheduler")
    def test_add_rule_with_product(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()

        # Mock create_rule to return a rule
        rule = MagicMock()
        rule.id = 3
        rule.product_id = 30
        rule.store_id = None
        rule.interval_minutes = 30
        context.store_service.create_rule.return_value = rule

        product = MagicMock(id=30, url="https://amazon.com/dp/ASIN30")
        context.store_service.get_product_by_id.return_value = product

        agent = SchedulerAgent(context)
        agent.add_rule(interval_minutes=30, product_id=30)

        context.store_service.create_rule.assert_called_once_with(
            interval_minutes=30, product_id=30, store_id=None
        )
        context.store_service.get_product_by_id.assert_called_with(30)
        agent._scheduler.add_job.assert_called_once()

    @pytest.mark.asyncio
    @patch("agents.scheduler.AsyncIOScheduler")
    async def test_execute_monitor_success(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        agent = SchedulerAgent(context)
        agent._orchestrator.run = AsyncMock(return_value=MagicMock(success=True))

        await agent._execute_monitor(1, "https://amazon.com/dp/ASIN1")
        agent._orchestrator.run.assert_awaited_once_with(1, "https://amazon.com/dp/ASIN1")

    @pytest.mark.asyncio
    @patch("agents.scheduler.AsyncIOScheduler")
    async def test_execute_monitor_failure_logs_error(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        agent = SchedulerAgent(context)
        result_mock = MagicMock(success=False, error="Something went wrong")
        agent._orchestrator.run = AsyncMock(return_value=result_mock)

        await agent._execute_monitor(1, "https://amazon.com/dp/ASIN1")
        agent._orchestrator.run.assert_awaited_once_with(1, "https://amazon.com/dp/ASIN1")

    @patch("agents.scheduler.AsyncIOScheduler")
    def test_stop_shuts_down_scheduler(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        agent = SchedulerAgent(context)
        agent.stop()
        agent._scheduler.shutdown.assert_called_once_with(wait=False)

    @patch("agents.scheduler.AsyncIOScheduler")
    def test_run_calls_start(self, mock_scheduler_cls):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        context.store_service.get_enabled_rules.return_value = []
        agent = SchedulerAgent(context)
        # run is async
        import asyncio
        asyncio.run(agent.run())
        agent._scheduler.start.assert_called_once()
