# Code Review Fix Report

## Summary
All 7 review findings have been addressed and verified. 66/66 tests pass.

## Fixes Applied

### Fix 1 — Falsy-zero bug in `services/store_service.py`
- Changed `if data.get("price")` → `if data.get("price") is not None`
- Changed `if data.get("rating")` → `if data.get("rating") is not None`
- Changed `rating=float(data["rating"])` → `rating=Decimal(str(data["rating"]))` to match `DECIMAL(3,2)` column type

### Fix 2 — SchedulerAgent.run() return type in `agents/scheduler.py`
- Added `AgentResult` import from `agents.base`
- Changed return type from `-> None` to `-> AgentResult`
- Added `return AgentResult(success=True)` after `self.start()`

### Fix 3 — Missing MonitorRule ↔ Store relationship in `models/tables.py`
- Added `store: Mapped[Optional["Store"]] = relationship(back_populates="monitor_rules")` to `MonitorRule`
- Added `monitor_rules: Mapped[list["MonitorRule"]] = relationship(back_populates="store")` to `Store`

### Fix 4 — Unused `proxy_enabled` in `config.py`
- Skipped (harmless, per instructions)

### Fix 5 — Deprecated `get_event_loop().run_forever()` in `main.py` and `cli.py`
- Replaced with `loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop); loop.run_forever()` in both files

### Fix 6 — Mail empty password guard in `notifiers/mail.py`
- Changed `if settings.smtp_user:` → `if settings.smtp_user and settings.smtp_password:`

### Fix 7 — CLI `remove` stub in `cli.py`
- Replaced `click.echo(f"删除规则 {rule_id}（功能待实现）")` with full implementation that disables the rule via database session

## Verification
- `pytest tests/ -v`: **66 passed, 0 failed** (0.77s)
- Git commit: `7946153` — "fix: address code review findings — falsy-zero, types, scheduler, relationships, deprecated API"
