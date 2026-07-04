"""NotifierAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.notifier import NotifierAgent
from agents.base import AgentContext


@pytest.fixture
def notifier():
    context = MagicMock(spec=AgentContext)
    return NotifierAgent(context)


class TestNotifierAgent:
    @pytest.mark.asyncio
    async def test_no_events(self, notifier):
        result = await notifier.run([])
        assert result.success is True
        assert len(result.data["channels"]) == 0

    @pytest.mark.asyncio
    async def test_with_events(self, notifier):
        from models.tables import ChangeEvent
        from datetime import datetime, timezone

        event = ChangeEvent(
            product_id=1,
            event_type="price_change",
            field_name="price",
            old_value="19.99",
            new_value="29.99",
            created_at=datetime.now(timezone.utc),
        )

        result = await notifier.run([event])
        assert result.success is True
        # 至少日志通道会启用
        assert "log" in result.data["channels"]
