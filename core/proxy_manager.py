"""代理 IP 池管理。"""

import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProxyEntry:
    url: str
    failures: int = 0
    max_failures: int = 3


class ProxyManager:
    """管理代理 IP 池，支持轮换和故障标记。"""

    def __init__(self, proxy_list: list[str] | None = None):
        self._proxies: list[ProxyEntry] = []
        if proxy_list:
            self._proxies = [ProxyEntry(url=p) for p in proxy_list]

    def add_proxy(self, proxy_url: str):
        self._proxies.append(ProxyEntry(url=proxy_url))

    def get_proxy(self) -> Optional[dict]:
        """获取一个可用代理。返回 Playwright 兼容格式。"""
        available = [p for p in self._proxies if p.failures < p.max_failures]
        if not available:
            return None
        entry = random.choice(available)
        return {"server": entry.url}

    def mark_bad(self, proxy: dict):
        """标记代理为不可用。"""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures += 1
                break

    def mark_good(self, proxy: dict):
        """标记代理恢复正常。"""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures = 0
                break

    @property
    def available_count(self) -> int:
        return sum(1 for p in self._proxies if p.failures < p.max_failures)
