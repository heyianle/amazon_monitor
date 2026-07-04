"""Scheduler Agent — 管理定时采集任务。"""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from agents.base import AgentContext, AgentResult, BaseAgent
from agents.orchestrator import OrchestratorAgent

logger = logging.getLogger("amazon_monitor.scheduler")


class SchedulerAgent(BaseAgent):
    """基于 APScheduler 管理定时任务。"""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self._scheduler = AsyncIOScheduler()
        self._orchestrator = OrchestratorAgent(context)

    def start(self):
        """启动调度器，加载所有启用的监控规则。"""
        rules = self.context.store_service.get_enabled_rules()
        for rule in rules:
            self._add_rule_job(rule)

        logger.info("Scheduler started with %d rule(s)", len(rules))
        self._scheduler.start()

    def add_rule(self, interval_minutes: int, product_id: int | None = None, store_id: int | None = None):
        """动态添加一条监控规则并创建调度任务。"""
        rule = self.context.store_service.create_rule(
            interval_minutes=interval_minutes,
            product_id=product_id,
            store_id=store_id,
        )
        self._add_rule_job(rule)
        logger.info("Added rule[%d]: interval=%dmin, product=%s, store=%s",
                     rule.id, interval_minutes, product_id, store_id)
        return rule

    def _add_rule_job(self, rule):
        """为监控规则创建 APScheduler 任务。"""
        job_id = f"monitor_{rule.id}"

        # 确定要监控的商品
        product_ids = []
        if rule.product_id:
            product_ids = [rule.product_id]
        elif rule.store_id:
            products = self.context.store_service.get_products_by_store(rule.store_id)
            product_ids = [p.id for p in products]

        for pid in product_ids:
            product = self.context.store_service.get_product_by_id(pid)
            if product is None:
                continue

            self._scheduler.add_job(
                self._execute_monitor,
                IntervalTrigger(minutes=rule.interval_minutes),
                args=[product.id, product.url],
                id=f"{job_id}_product_{pid}",
                replace_existing=True,
                next_run_time=datetime.now(timezone.utc),
            )

    async def _execute_monitor(self, product_id: int, url: str):
        """执行一次监控采集。"""
        logger.info("Executing scheduled monitor for product[%d]", product_id)
        result = await self._orchestrator.run(product_id, url)
        if not result.success:
            logger.error("Scheduled monitor failed for product[%d]: %s",
                         product_id, result.error)

    def stop(self):
        """停止调度器。"""
        self._scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

    async def run(self, **kwargs) -> AgentResult:
        """BaseAgent 接口兼容（调度器通过 start/stop 控制）。"""
        self.start()
        return AgentResult(success=True)
