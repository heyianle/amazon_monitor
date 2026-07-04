### Task 4: 鎶借薄鍩虹被涓?Agent 缁撴灉绫诲瀷

**Files:**
- Create: `agents/base.py`
- Create: `tests/agents/test_base.py`

**Interfaces:**
- Consumes: (鏃?
- Produces:
  - `base.AgentContext` dataclass
  - `base.AgentResult` dataclass
  - `base.BaseAgent` abstract class

- [ ] **Step 1: 鍐欏叆 agents/base.py**

```python
"""Agent 鎶借薄鍩虹被涓庝笂涓嬫枃绫诲瀷銆?""

from dataclasses import dataclass, field
from typing import Any, Optional

from services.store_service import StoreService


@dataclass
class AgentContext:
    """Agent 鎵ц涓婁笅鏂囷紝鍖呭惈鎵€鏈?Agent 鍏变韩鐨勪緷璧栥€?""
    store_service: StoreService
    config: Any  # Settings object
    extra: dict = field(default_factory=dict)


@dataclass
class AgentResult:
    """Agent 鎵ц缁撴灉銆?""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


class BaseAgent:
    """鎵€鏈?Agent 鐨勬娊璞″熀绫汇€?""

    def __init__(self, context: AgentContext):
        self.context = context

    async def run(self, **kwargs) -> AgentResult:
        """鎵ц Agent 浠诲姟銆傚瓙绫诲繀椤诲疄鐜版鏂规硶銆?""
        raise NotImplementedError
```

- [ ] **Step 2: 鍐欏叆 tests/agents/test_base.py**

```python
"""BaseAgent 娴嬭瘯銆?""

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
```

- [ ] **Step 3: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_base.py -v
git add -A
git commit -m "feat: add BaseAgent, AgentContext, AgentResult"
```

---
