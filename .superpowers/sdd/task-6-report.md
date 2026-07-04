# Task 6 — Scraper Agent

**Status:** DONE

## Summary

Implemented `ScraperAgent` in `agents/scraper.py` and its unit tests in `tests/agents/test_scraper.py`.

## Deliverables

- **`agents/scraper.py`** — `ScraperAgent` class extending `BaseAgent` with:
  - `run(url, proxy=None)` async method that:
    - Lazily initializes `BrowserPool` and `ProxyManager` from context config (or global `settings`)
    - Applies a random delay between `request_delay_min` and `request_delay_max`
    - Gets a Playwright browser context (optionally with proxy)
    - Sets a random viewport size (1200–1400 × 800–900)
    - Navigates to the URL (30s timeout, `domcontentloaded`)
    - Waits 2–4 seconds, simulates human-like scrolling
    - Captures full page HTML
    - Detects CAPTCHA pages via `is_captcha_page` and marks proxy as bad on CAPTCHA hits
    - Returns `AgentResult(success=True, data={"html": html})` on success, or `AgentResult(success=False, error=...)` on failure

- **`tests/agents/test_scraper.py`** — 2 tests:
  - `test_init` — verifies `ScraperAgent` can be instantiated
  - `test_run_returns_agent_result` — verifies `run()` returns an `AgentResult` with `html` in data (mocked)

## Verification

- `pytest tests/agents/test_scraper.py -v` — **2 passed**
- `pytest tests/ -v` — **36 passed** (no regressions)
- `git commit` — `36e098c` `feat: add ScraperAgent`
