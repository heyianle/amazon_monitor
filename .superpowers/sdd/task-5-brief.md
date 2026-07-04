### Task 5: 閲囬泦鏍稿績缁勪欢

**Files:**
- Create: `core/proxy_manager.py`
- Create: `core/browser_pool.py`
- Create: `core/captcha_handler.py`
- Create: `tests/core/test_proxy_manager.py`
- Create: `tests/core/test_captcha_handler.py`

**Interfaces:**
- Consumes: `config.Settings`
- Produces:
  - `proxy_manager.ProxyManager.get_proxy() -> dict | None`
  - `proxy_manager.ProxyManager.mark_bad(proxy: dict)`
  - `browser_pool.BrowserPool` (绠＄悊 Playwright browser context)
  - `captcha_handler.is_captcha_page(html: str) -> bool`

- [ ] **Step 1: 鍐欏叆 core/proxy_manager.py**

```python
"""浠ｇ悊 IP 姹犵鐞嗐€?""

import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProxyEntry:
    url: str
    failures: int = 0
    max_failures: int = 3


class ProxyManager:
    """绠＄悊浠ｇ悊 IP 姹狅紝鏀寔杞崲鍜屾晠闅滄爣璁般€?""

    def __init__(self, proxy_list: list[str] | None = None):
        self._proxies: list[ProxyEntry] = []
        if proxy_list:
            self._proxies = [ProxyEntry(url=p) for p in proxy_list]

    def add_proxy(self, proxy_url: str):
        self._proxies.append(ProxyEntry(url=proxy_url))

    def get_proxy(self) -> Optional[dict]:
        """鑾峰彇涓€涓彲鐢ㄤ唬鐞嗐€傝繑鍥?Playwright 鍏煎鏍煎紡銆?""
        available = [p for p in self._proxies if p.failures < p.max_failures]
        if not available:
            return None
        entry = random.choice(available)
        return {"server": entry.url}

    def mark_bad(self, proxy: dict):
        """鏍囪浠ｇ悊涓轰笉鍙敤銆?""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures += 1
                break

    def mark_good(self, proxy: dict):
        """鏍囪浠ｇ悊鎭㈠姝ｅ父銆?""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures = 0
                break

    @property
    def available_count(self) -> int:
        return sum(1 for p in self._proxies if p.failures < p.max_failures)
```

- [ ] **Step 2: 鍐欏叆 core/browser_pool.py**

```python
"""Playwright 娴忚鍣ㄥ疄渚嬬鐞嗘睜銆?""

import asyncio
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright

from config import Settings


class BrowserPool:
    """绠＄悊 Playwright 娴忚鍣ㄥ疄渚嬶紝鏀寔澶嶇敤銆?""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    async def start(self):
        """鍚姩娴忚鍣ㄣ€?""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self._settings.browser_headless,
        )

    async def get_context(self, proxy: dict | None = None) -> BrowserContext:
        """鑾峰彇涓€涓柊鐨勬祻瑙堝櫒涓婁笅鏂囷紙闅旂鐨勪細璇濓級銆?""
        if self._browser is None:
            await self.start()

        kwargs = {}
        if proxy:
            kwargs["proxy"] = proxy

        context = await self._browser.new_context(**kwargs)
        return context

    async def close(self):
        """鍏抽棴鎵€鏈夋祻瑙堝櫒瀹炰緥銆?""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
```

- [ ] **Step 3: 鍐欏叆 core/captcha_handler.py**

```python
"""Captcha 妫€娴嬩笌澶勭悊銆?""

import re


CAPTCHA_KEYWORDS = [
    "captcha",
    "enter the characters",
    "type the characters",
    "verify you are human",
    "sorry, we need to make sure you are not a robot",
    "robot check",
]


def is_captcha_page(html: str) -> bool:
    """妫€娴嬮〉闈㈡槸鍚︿负 Captcha 楠岃瘉椤点€?""
    html_lower = html.lower()
    for keyword in CAPTCHA_KEYWORDS:
        if keyword in html_lower:
            return True
    # 妫€鏌ュ父瑙佺殑 CAPTCHA URL 妯″紡
    if "amazon.com/errors/validateCaptcha" in html:
        return True
    return False


def extract_captcha_url(html: str) -> str | None:
    """浠?Captcha 椤甸潰鎻愬彇楠岃瘉鍥剧墖 URL銆?""
    match = re.search(r'<img[^>]*src=["\']([^"\']*captcha[^"\']*)["\']', html, re.IGNORECASE)
    if match:
        return match.group(1)
    return None
```

- [ ] **Step 4: 鍐欏叆 tests/core/test_proxy_manager.py**

```python
"""ProxyManager 娴嬭瘯銆?""

from core.proxy_manager import ProxyManager


class TestProxyManager:
    def test_empty_pool(self):
        pm = ProxyManager()
        assert pm.get_proxy() is None

    def test_get_proxy(self):
        pm = ProxyManager(["http://proxy1:8080", "http://proxy2:8080"])
        proxy = pm.get_proxy()
        assert proxy is not None
        assert "server" in proxy

    def test_mark_bad(self):
        pm = ProxyManager(["http://proxy1:8080"])
        proxy = pm.get_proxy()
        pm.mark_bad(proxy)
        pm.mark_bad(proxy)
        pm.mark_bad(proxy)
        assert pm.available_count == 0

    def test_mark_good(self):
        pm = ProxyManager(["http://proxy1:8080"])
        proxy = pm.get_proxy()
        pm.mark_bad(proxy)
        pm.mark_good(proxy)
        assert pm.available_count == 1
```

- [ ] **Step 5: 鍐欏叆 tests/core/test_captcha_handler.py**

```python
"""Captcha 妫€娴嬫祴璇曘€?""

from core.captcha_handler import is_captcha_page, extract_captcha_url


class TestIsCaptchaPage:
    def test_normal_page(self):
        html = "<html><body><h1>Product Title</h1></body></html>"
        assert is_captcha_page(html) is False

    def test_captcha_page_keyword(self):
        html = '<html><body><form><input type="text">enter the characters</form></body></html>'
        assert is_captcha_page(html) is True

    def test_captcha_page_url(self):
        html = '<html><body><img src="/errors/validateCaptcha"></body></html>'
        assert is_captcha_page(html) is True


class TestExtractCaptchaUrl:
    def test_extract(self):
        html = '<html><body><img src="https://amazon.com/captcha/abc123"></body></html>'
        url = extract_captcha_url(html)
        assert url is not None
        assert "captcha" in url

    def test_no_captcha(self):
        html = "<html><body><img src='product.jpg'></body></html>"
        assert extract_captcha_url(html) is None
```

- [ ] **Step 6: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/core/ -v
git add -A
git commit -m "feat: add proxy manager, browser pool, captcha handler"
```

---
