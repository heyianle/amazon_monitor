"""Webhook 通知（企业微信 / Slack / 通用）。"""

import json
import logging

import aiohttp

from config import settings
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


async def notify_webhook(events: list[ChangeEvent]) -> bool:
    """通过 Webhook 发送通知。"""
    if not settings.webhook_url:
        logger.debug("Webhook URL not configured, skipping webhook notification")
        return False

    try:
        payload = {
            "msgtype": "text",
            "text": {
                "content": (
                    f"Amazon Monitor 数据变化通知\n"
                    f"共{len(events)} 项变化\n"
                    + "\n".join(
                        f"- [{e.event_type}] {e.field_name}: "
                        f"{e.old_value or '无'} → {e.new_value or '无'}"
                        for e in events
                    )
                ),
            },
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                settings.webhook_url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    logger.error("Webhook returned status %d", resp.status)
                    return False

        logger.info("Sent webhook notification with %d events", len(events))
        return True

    except Exception as e:
        logger.error("Failed to send webhook notification: %s", e)
        return False
