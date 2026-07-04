### Task 8: Analyzer Agent

**Files:**
- Create: `agents/analyzer.py`
- Create: `tests/agents/test_analyzer.py`

**Interfaces:**
- Consumes: `services.store_service.StoreService`锛堣幏鍙栧巻鍙插揩鐓э級
- Produces: `analyzer.AnalyzerAgent.run(product_id: int, new_data: dict) -> AgentResult` 杩斿洖 `{"events": [ChangeEvent, ...]}`

- [ ] **Step 1: 鍐欏叆 agents/analyzer.py**

```python
"""Analyzer Agent 鈥?瀵规瘮鏂版暟鎹笌鍘嗗彶蹇収锛屾娴嬪彉鍖栥€?""

from datetime import datetime, timezone

from agents.base import AgentResult, BaseAgent
from models.tables import ChangeEvent


class AnalyzerAgent(BaseAgent):
    """瀵规瘮鏂伴噰闆嗘暟鎹笌鏈€鏂板巻鍙插揩鐓э紝鐢熸垚 ChangeEvent銆?""

    async def run(self, product_id: int, new_data: dict) -> AgentResult:
        """鍒嗘瀽鏁版嵁鍙樺寲锛岃繑鍥?ChangeEvent 鍒楄〃銆?""
        try:
            store_service = self.context.store_service
            latest = store_service.get_latest_snapshot(product_id)

            events: list[ChangeEvent] = []
            now = datetime.now(timezone.utc)

            if latest is None:
                # 棣栨蹇収锛屾棤鍘嗗彶瀵规瘮
                return AgentResult(success=True, data={"events": [], "is_first": True})

            # 瑕佸姣旂殑瀛楁
            comparisons = [
                ("price_change", "price", lambda: float(latest.price) if latest.price else None),
                ("stock_change", "stock_status", lambda: latest.stock_status),
                ("bsr_change", "bsr", lambda: latest.bsr),
                ("rating_change", "rating", lambda: float(latest.rating) if latest.rating else None),
                ("review_change", "review_count", lambda: latest.review_count),
                ("listing_change", "title", lambda: latest.title),
            ]

            for event_type, field_name, get_old_value in comparisons:
                old_val = get_old_value()
                new_val = new_data.get(field_name)

                if old_val is None and new_val is None:
                    continue

                if old_val != new_val:
                    events.append(ChangeEvent(
                        product_id=product_id,
                        event_type=event_type,
                        field_name=field_name,
                        old_value=str(old_val) if old_val is not None else None,
                        new_value=str(new_val) if new_val is not None else None,
                        diff={"old": old_val, "new": new_val},
                        created_at=now,
                    ))

            # 淇濆瓨浜嬩欢
            for event in events:
                store_service.save_change_event(event)

            return AgentResult(success=True, data={
                "events": events,
                "is_first": False,
                "change_count": len(events),
            })

        except Exception as e:
            return AgentResult(success=False, error=str(e))
```

- [ ] **Step 2: 鍐欏叆 tests/agents/test_analyzer.py**

```python
"""AnalyzerAgent 娴嬭瘯銆?""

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
```

- [ ] **Step 3: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_analyzer.py -v
git add -A
git commit -m "feat: add AnalyzerAgent with change detection"
```

---
