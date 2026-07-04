# Task 5 Report: Core Components

## Status: DONE

## Completed

### Files Created
1. **`core/proxy_manager.py`** — `ProxyManager` class with `ProxyEntry` dataclass. Supports proxy rotation (`get_proxy`), failure marking (`mark_bad`), recovery (`mark_good`), and availability tracking (`available_count`).
2. **`core/browser_pool.py`** — `BrowserPool` class wrapping Playwright. Manages `async_playwright` lifecycle — `start()`, `get_context()` (with optional proxy), `close()`.
3. **`core/captcha_handler.py`** — `is_captcha_page()` (keyword + URL pattern detection) and `extract_captcha_url()` (regex extraction of captcha image URLs).
4. **`tests/core/test_proxy_manager.py`** — 4 unit tests covering empty pool, get_proxy, mark_bad (exhaustion), mark_good (recovery).
5. **`tests/core/test_captcha_handler.py`** — 5 unit tests covering normal page, keyword detection, URL detection, extract with captcha, extract without captcha.

### Verification
- `pytest tests/core/ -v` — **9/9 passed** (0.03s)
- Git commit `102a84e`: `"feat: add proxy manager, browser pool, captcha handler"`

## Notes
- `BrowserPool` requires `playwright` + Chromium installed for integration use; unit tests skipped that dependency — only state-management logic tested.
- `ProxyManager.get_proxy()` returns Playwright-compatible `{"server": url}` dicts.
- All code written exactly per the brief specification.
