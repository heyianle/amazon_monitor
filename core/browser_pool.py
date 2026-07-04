"""Playwright 浏览器实例管理池。"""

import asyncio
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright

from config import Settings


class BrowserPool:
    """管理 Playwright 浏览器实例，支持复用。"""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    async def start(self):
        """启动浏览器。"""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self._settings.browser_headless,
        )

    async def get_context(self, proxy: dict | None = None) -> BrowserContext:
        """获取一个新的浏览器上下文（隔离的会话）。"""
        if self._browser is None:
            await self.start()

        kwargs = {}
        if proxy:
            kwargs["proxy"] = proxy

        context = await self._browser.new_context(**kwargs)
        return context

    async def close(self):
        """关闭所有浏览器实例。"""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
