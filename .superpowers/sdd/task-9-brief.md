### Task 9: Notifier Agent

**Files:**
- Create: `notifiers/logger.py`
- Create: `notifiers/mail.py`
- Create: `notifiers/webhook.py`
- Create: `agents/notifier.py`
- Create: `tests/agents/test_notifier.py`

**Interfaces:**
- Consumes: `models.tables.ChangeEvent`
- Produces: `notifier.NotifierAgent.run(events: list[ChangeEvent]) -> AgentResult`

- [ ] **Step 1: 鍐欏叆 notifiers/logger.py**

```python
"""鏈湴鏃ュ織閫氱煡銆?""

import logging
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


def notify_log(events: list[ChangeEvent]):
    """灏嗗彉鍖栦簨浠跺啓鍏ユ棩蹇椼€?""
    for event in events:
        logger.info(
            "Product[%d] %s: %s -> %s",
            event.product_id,
            event.event_type,
            event.old_value or "(none)",
            event.new_value or "(none)",
        )
```

- [ ] **Step 2: 鍐欏叆 notifiers/mail.py**

```python
"""閭欢閫氱煡銆?""

import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from config import settings
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


def notify_mail(events: list[ChangeEvent]) -> bool:
    """閫氳繃 SMTP 鍙戦€侀偖浠堕€氱煡銆?""
    if not settings.smtp_host:
        logger.debug("SMTP not configured, skipping mail notification")
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"Amazon Monitor: {len(events)} change(s) detected"
        msg["From"] = settings.notification_email_from
        msg["To"] = settings.notification_email_to

        body_lines = ["Amazon Monitor - 鏁版嵁鍙樺寲閫氱煡\n", "=" * 40]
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
            if settings.smtp_user:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)

        logger.info("Sent email notification with %d events", len(events))
        return True

    except Exception as e:
        logger.error("Failed to send email notification: %s", e)
        return False
```

- [ ] **Step 3: 鍐欏叆 notifiers/webhook.py**

```python
"""Webhook 閫氱煡锛堜紒涓氬井淇?/ Slack / 閫氱敤锛夈€?""

import json
import logging

import aiohttp

from config import settings
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


async def notify_webhook(events: list[ChangeEvent]) -> bool:
    """閫氳繃 Webhook 鍙戦€侀€氱煡銆?""
    if not settings.webhook_url:
        logger.debug("Webhook URL not configured, skipping webhook notification")
        return False

    try:
        payload = {
            "msgtype": "text",
            "text": {
                "content": (
                    f"Amazon Monitor 鏁版嵁鍙樺寲閫氱煡\n"
                    f"鍏?{len(events)} 椤瑰彉鍖朶n"
                    + "\n".join(
                        f"- [{e.event_type}] {e.field_name}: "
                        f"{e.old_value or '鏃?} 鈫?{e.new_value or '鏃?}"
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
```

- [ ] **Step 4: 鍐欏叆 agents/notifier.py**

```python
"""Notifier Agent 鈥?鍙戦€佸彉鍖栭€氱煡銆?""

from agents.base import AgentResult, BaseAgent
from notifiers.logger import notify_log
from notifiers.mail import notify_mail
from notifiers.webhook import notify_webhook


class NotifierAgent(BaseAgent):
    """璐熻矗灏嗗彉鍖栦簨浠堕€氳繃澶氱娓犻亾閫氱煡鐢ㄦ埛銆?""

    async def run(self, events: list) -> AgentResult:
        """鍙戦€侀€氱煡銆?""
        try:
            if not events:
                return AgentResult(success=True, data={"channels": []})

            channels = []

            # 1. 鏈湴鏃ュ織锛堝缁堝惎鐢級
            notify_log(events)
            channels.append("log")

            # 2. 閭欢閫氱煡
            mail_sent = notify_mail(events)
            if mail_sent:
                channels.append("mail")

            # 3. Webhook 閫氱煡
            webhook_sent = await notify_webhook(events)
            if webhook_sent:
                channels.append("webhook")

            return AgentResult(success=True, data={
                "channels": channels,
                "events_count": len(events),
            })

        except Exception as e:
            return AgentResult(success=False, error=str(e))
```

- [ ] **Step 5: 鍐欏叆 tests/agents/test_notifier.py**

```python
"""NotifierAgent 娴嬭瘯銆?""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.notifier import NotifierAgent
from agents.base import AgentContext


@pytest.fixture
def notifier():
    context = MagicMock(spec=AgentContext)
    return NotifierAgent(context)


class TestNotifierAgent:
    @pytest.mark.asyncio
    async def test_no_events(self, notifier):
        result = await notifier.run([])
        assert result.success is True
        assert len(result.data["channels"]) == 0

    @pytest.mark.asyncio
    async def test_with_events(self, notifier):
        from models.tables import ChangeEvent
        from datetime import datetime, timezone

        event = ChangeEvent(
            product_id=1,
            event_type="price_change",
            field_name="price",
            old_value="19.99",
            new_value="29.99",
            created_at=datetime.now(timezone.utc),
        )

        result = await notifier.run([event])
        assert result.success is True
        # 鑷冲皯鏃ュ織閫氶亾浼氬惎鐢?        assert "log" in result.data["channels"]
```

- [ ] **Step 6: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/agents/test_notifier.py -v
git add -A
git commit -m "feat: add NotifierAgent with log, mail, webhook channels"
```

---
