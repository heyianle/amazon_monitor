"""邮件通知。"""

import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from config import settings
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


def notify_mail(events: list[ChangeEvent]) -> bool:
    """通过 SMTP 发送邮件通知。"""
    if not settings.smtp_host:
        logger.debug("SMTP not configured, skipping mail notification")
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"Amazon Monitor: {len(events)} change(s) detected"
        msg["From"] = settings.notification_email_from
        msg["To"] = settings.notification_email_to

        body_lines = ["Amazon Monitor - 数据变化通知\n", "=" * 40]
        for event in events:
            body_lines.append(
                f"\nProduct ID: {event.product_id}\n"
                f"Type: {event.event_type}\n"
                f"Field: {event.field_name}\n"
                f"From: {event.old_value or '(none)'}\n"
                f"To:   {event.new_value or '(none)'}\n"
                f"Time: {event.created_at}\n"
            )
        msg.set_content("\n".join(body_lines))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_user and settings.smtp_password:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)

        logger.info("Sent email notification with %d events", len(events))
        return True

    except Exception as e:
        logger.error("Failed to send email notification: %s", e)
        return False
