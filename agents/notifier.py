"""Notifier Agent — 发送变更通知。"""

from agents.base import AgentResult, BaseAgent
from notifiers.logger import notify_log
from notifiers.mail import notify_mail
from notifiers.webhook import notify_webhook


class NotifierAgent(BaseAgent):
    """负责将变更事件通过多种渠道通知用户。"""

    async def run(self, events: list) -> AgentResult:
        """发送通知。"""
        try:
            if not events:
                return AgentResult(success=True, data={"channels": []})

            channels = []

            # 1. 本地日志（始终启用）
            notify_log(events)
            channels.append("log")

            # 2. 邮件通知
            mail_sent = notify_mail(events)
            if mail_sent:
                channels.append("mail")

            # 3. Webhook 通知
            webhook_sent = await notify_webhook(events)
            if webhook_sent:
                channels.append("webhook")

            return AgentResult(success=True, data={
                "channels": channels,
                "events_count": len(events),
            })

        except Exception as e:
            return AgentResult(success=False, error=str(e))
