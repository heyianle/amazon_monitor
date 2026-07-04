### Task 11: Scheduler Agent

**Files:**
- Create: `agents/scheduler.py`
- Create: `tests/agents/test_scheduler.py`

**Interfaces:**
- Consumes: `services.store_service.StoreService`, `OrchestratorAgent`
- Produces: `scheduler.SchedulerAgent` (APScheduler 灏佽)

- [ ] **Step 1: 鍐欏叆 agents/scheduler.py**

```python
"""Scheduler Agent 鈥?绠＄悊瀹氭椂閲囬泦浠诲姟銆?""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from agents.base import AgentContext, BaseAgent
from agents.orchestrator import OrchestratorAgent

logger = logging.getLogger("amazon_monitor.scheduler")


class SchedulerAgent(BaseAgent):
    """鍩轰簬 APScheduler 绠＄悊瀹氭椂浠诲姟銆?""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self._scheduler = AsyncIOScheduler()
        self._orchestrator = OrchestratorAgent(context)

    def start(self):
        """鍚姩璋冨害鍣紝鍔犺浇鎵€鏈夊惎鐢ㄧ殑鐩戞帶瑙勫垯銆?""
        rules = self.context.store_service.get_enabled_rules()
        for rule in rules:
            self._add_rule_job(rule)

        logger.info("Scheduler started with %d rule(s)", len(rules))
        self._scheduler.start()

    def add_rule(self, interval_minutes: int, product_id: int | None = None, store_id: int | None = None):
        """鍔ㄦ€佹坊鍔犱竴鏉＄洃鎺ц鍒欏苟鍒涘缓璋冨害浠诲姟銆?""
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
        """涓虹洃鎺ц鍒欏垱寤?APScheduler 浠诲姟銆?""
        job_id = f"monitor_{rule.id}"

        # 纭畾瑕佺洃鎺х殑鍟嗗搧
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
        """鎵ц涓€娆＄洃鎺ч噰闆嗐€?""
        logger.info("Executing scheduled monitor for product[%d]", product_id)
        result = await self._orchestrator.run(product_id, url)
        if not result.success:
            logger.error("Scheduled monitor failed for product[%d]: %s",
                         product_id, result.error)

    def stop(self):
        """鍋滄璋冨害鍣ㄣ€?""
        self._scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

    async def run(self, **kwargs) -> None:
        """BaseAgent 鎺ュ彛鍏煎锛堣皟搴﹀櫒閫氳繃 start/stop 鎺у埗锛夈€?""
        self.start()
```

- [ ] **Step 2: 鍐欏叆 tests/agents/test_scheduler.py**

```python
"""SchedulerAgent 娴嬭瘯銆?""

from unittest.mock import MagicMock, patch

from agents.scheduler import SchedulerAgent
from agents.base import AgentContext


class TestSchedulerAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        context.store_service.get_enabled_rules.return_value = []
        agent = SchedulerAgent(context)
        assert agent is not None
```

- [ ] **Step 3: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_scheduler.py -v
git add -A
git commit -m "feat: add SchedulerAgent with APScheduler"
```

---
