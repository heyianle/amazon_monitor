"""本地日志通知。"""

import logging
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


def notify_log(events: list[ChangeEvent]):
    """将变更事件写入日志。"""
    for event in events:
        logger.info(
            "Product[%d] %s: %s -> %s",
            event.product_id,
            event.event_type,
            event.old_value or "(none)",
            event.new_value or "(none)",
        )
