"""Agent 抽象基类与上下文类型。"""

from dataclasses import dataclass, field
from typing import Any, Optional

from services.store_service import StoreService


@dataclass
class AgentContext:
    """Agent 执行上下文，包含所有 Agent 共享的依赖。"""
    store_service: StoreService
    config: Any  # Settings object
    extra: dict = field(default_factory=dict)


@dataclass
class AgentResult:
    """Agent 执行结果。"""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


class BaseAgent:
    """所有 Agent 的抽象基类。"""

    def __init__(self, context: AgentContext):
        self.context = context

    async def run(self, **kwargs) -> AgentResult:
        """执行 Agent 任务。子类必须实现此方法。"""
        raise NotImplementedError
