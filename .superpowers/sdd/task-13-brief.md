### Task 13: 涓诲叆鍙ｄ笌闆嗘垚娴嬭瘯

**Files:**
- Modify: `main.py`

- [ ] **Step 1: 鏇存柊 main.py**

```python
"""Amazon Monitor 鈥?澶欰gent鏁版嵁鐩戞帶绯荤粺鍏ュ彛銆?""

import asyncio
import logging

from agents.base import AgentContext
from agents.scheduler import SchedulerAgent
from config import settings
from models.database import DatabaseManager
from services.store_service import StoreService


def main():
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("amazon_monitor")

    logger.info("Starting Amazon Monitor System...")

    # 鍒濆鍖栨暟鎹簱
    db_manager = DatabaseManager(settings.database_url)
    db_manager.create_all()
    logger.info("Database initialized: %s", settings.database_url)

    # 鍒涘缓涓婁笅鏂?    store_service = StoreService(db_manager)
    context = AgentContext(store_service=store_service, config=settings)

    # 鍚姩璋冨害鍣?    scheduler = SchedulerAgent(context)
    scheduler.start()

    logger.info("System ready. Press Ctrl+C to stop.")

    try:
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()
        logger.info("Goodbye.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 鏁翠綋楠岃瘉**

```bash
cd amazon_monitor
# 鍒涘缓娴嬭瘯鏁版嵁搴?python -c "from models.database import DatabaseManager; from config import settings; DatabaseManager(settings.database_url).create_all(); print('DB OK')"

# 杩愯鎵€鏈夋祴璇?pytest tests/ -v --cov=agents --cov=models --cov=services --cov=core

# 娴嬭瘯 CLI
python cli.py add --url "https://www.amazon.com/dp/B0TESTASIN01" --interval 60
python cli.py status
```

- [ ] **Step 3: 鏈€缁堟彁浜?*

```bash
git add -A
git commit -m "feat: complete Amazon Monitor multi-agent system"
```

---
