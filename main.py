"""Amazon Monitor — Multi-Agent Data Monitoring System Entry."""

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

    # Initialize database
    db_manager = DatabaseManager(settings.database_url)
    db_manager.create_all()
    logger.info("Database initialized: %s", settings.database_url)

    # Create context
    store_service = StoreService(db_manager)
    context = AgentContext(store_service=store_service, config=settings)

    # Start scheduler
    scheduler = SchedulerAgent(context)
    scheduler.start()

    logger.info("System ready. Press Ctrl+C to stop.")

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()
        logger.info("Goodbye.")


if __name__ == "__main__":
    main()
