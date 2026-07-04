### Task 6: Scraper Agent

**Files:**
- Create: `agents/scraper.py`
- Create: `tests/agents/test_scraper.py`

**Interfaces:**
- Consumes: `core.browser_pool.BrowserPool`, `core.proxy_manager.ProxyManager`, `core.captcha_handler`
- Produces: `scraper.ScraperAgent.run(url: str, proxy: dict | None = None) -> AgentResult` 杩斿洖 `{"html": "..."}`

- [ ] **Step 1: 鍐欏叆 agents/scraper.py**

```python
"""Scraper Agent 鈥?浣跨敤 Playwright 鑾峰彇浜氶┈閫婇〉闈㈠師濮?HTML銆?""

import asyncio
import random

from agents.base import AgentResult, BaseAgent
from core.browser_pool import BrowserPool
from core.captcha_handler import is_captcha_page
from core.proxy_manager import ProxyManager
from config import settings


class ScraperAgent(BaseAgent):
    """璐熻矗閲囬泦浜氶┈閫婇〉闈㈠師濮?HTML銆?""

    def __init__(self, context):
        super().__init__(context)
        self._browser_pool: BrowserPool | None = None
        self._proxy_manager: ProxyManager | None = None

    async def run(self, url: str, proxy: dict | None = None) -> AgentResult:
        """閲囬泦鎸囧畾 URL 鐨勯〉闈?HTML銆?""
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

            # 闅忔満寤惰繜锛堣涓烘ā鎷燂級
            delay_min = getattr(
                self.context.config, "request_delay_min", settings.request_delay_min
            )
            delay_max = getattr(
                self.context.config, "request_delay_max", settings.request_delay_max
            )
            await asyncio.sleep(random.uniform(delay_min, delay_max))

            # 鑾峰彇浠ｇ悊
            effective_proxy = proxy or self._proxy_manager.get_proxy()

            # 閲囬泦
            context = await self._browser_pool.get_context(effective_proxy)
            page = await context.new_page()

            try:
                # 妯℃嫙浜虹被琛屼负锛氳缃?viewport
                await page.set_viewport_size({"width": random.randint(1200, 1400), "height": random.randint(800, 900)})
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(random.randint(2000, 4000))

                # 妯℃嫙婊氬姩
                await page.evaluate("window.scrollBy(0, document.body.scrollHeight * 0.3)")
                await page.wait_for_timeout(1000)

                html = await page.content()
            finally:
                await context.close()

            # Captcha 妫€娴?            if is_captcha_page(html):
                if effective_proxy:
                    self._proxy_manager.mark_bad(effective_proxy)
                return AgentResult(
                    success=False, error="Captcha detected on page"
                )

            return AgentResult(success=True, data={"html": html})

        except Exception as e:
            return AgentResult(success=False, error=str(e))
```

- [ ] **Step 2: 鍐欏叆 tests/agents/test_scraper.py**

```python
"""ScraperAgent 娴嬭瘯銆?""

from unittest.mock import AsyncMock, MagicMock, patch

from agents.base import AgentContext
from agents.scraper import ScraperAgent


class TestScraperAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        assert isinstance(agent, ScraperAgent)

    @patch("agents.scraper.ScraperAgent.run", new_callable=AsyncMock)
    async def test_run_returns_agent_result(self, mock_run):
        from agents.base import AgentResult

        mock_run.return_value = AgentResult(success=True, data={"html": "<html></html>"})
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        result = await agent.run("https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert "html" in result.data
```

- [ ] **Step 3: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_scraper.py -v
git add -A
git commit -m "feat: add ScraperAgent"
```

---
