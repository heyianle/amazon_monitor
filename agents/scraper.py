"""Scraper Agent — 使用 Playwright 获取亚马逊页面原始 HTML。"""

import asyncio
import random

from agents.base import AgentResult, BaseAgent
from core.browser_pool import BrowserPool
from core.captcha_handler import is_captcha_page
from core.proxy_manager import ProxyManager
from config import settings


class ScraperAgent(BaseAgent):
    """负责采集亚马逊页面原始 HTML。"""

    def __init__(self, context):
        super().__init__(context)
        self._browser_pool: BrowserPool | None = None
        self._proxy_manager: ProxyManager | None = None

    async def run(self, url: str, proxy: dict | None = None) -> AgentResult:
        """采集指定 URL 的页面 HTML。"""
        try:
            if self._browser_pool is None:
                self._browser_pool = BrowserPool(
                    self.context.config if hasattr(self.context, "config") else settings
                )

            if self._proxy_manager is None:
                proxy_list_str = getattr(
                    self.context.config, "proxy_list", ""
                ) if hasattr(self.context, "config") else settings.proxy_list
                proxy_urls = [p.strip() for p in proxy_list_str.split(",") if p.strip()]
                self._proxy_manager = ProxyManager(proxy_urls)

            # 随机延迟（行为模拟）
            delay_min = getattr(
                self.context.config, "request_delay_min", settings.request_delay_min
            )
            delay_max = getattr(
                self.context.config, "request_delay_max", settings.request_delay_max
            )
            await asyncio.sleep(random.uniform(delay_min, delay_max))

            # 获取代理
            effective_proxy = proxy or self._proxy_manager.get_proxy()

            # 采集
            context = await self._browser_pool.get_context(effective_proxy)
            page = await context.new_page()

            try:
                # 模拟人类行为：设置 viewport
                await page.set_viewport_size({"width": random.randint(1200, 1400), "height": random.randint(800, 900)})
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(random.randint(2000, 4000))

                # 模拟滚动
                await page.evaluate("window.scrollBy(0, document.body.scrollHeight * 0.3)")
                await page.wait_for_timeout(1000)

                html = await page.content()
            finally:
                await context.close()

            # Captcha 检测
            if is_captcha_page(html):
                if effective_proxy:
                    self._proxy_manager.mark_bad(effective_proxy)
                return AgentResult(
                    success=False, error="Captcha detected on page"
                )

            return AgentResult(success=True, data={"html": html})

        except Exception as e:
            return AgentResult(success=False, error=str(e))
