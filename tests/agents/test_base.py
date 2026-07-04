"""BaseAgent 测试。"""

from dataclasses import dataclass
from unittest.mock import MagicMock

from agents.base import AgentContext, AgentResult, BaseAgent


@dataclass
class FakeConfig:
    log_level: str = "DEBUG"


class TestAgentResult:
    def test_success_result(self):
        result = AgentResult(success=True, data={"key": "value"})
        assert result.success is True
        assert result.data["key"] == "value"

    def test_error_result(self):
        result = AgentResult(success=False, error="something failed")
        assert result.success is False
        assert result.error == "something failed"

    def test_default_values(self):
        result = AgentResult(success=True)
        assert result.data is None
        assert result.error is None


class TestBaseAgent:
    def test_run_raises_not_implemented(self):
        context = AgentContext(
            store_service=MagicMock(),
            config=FakeConfig(),
        )
        agent = BaseAgent(context)

        import pytest
        with pytest.raises(NotImplementedError):
            import asyncio
            asyncio.run(agent.run())
