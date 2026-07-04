"""Analyzer Agent — 对比新数据与历史快照，检测变化。"""

from datetime import datetime, timezone

from agents.base import AgentResult, BaseAgent
from models.tables import ChangeEvent


class AnalyzerAgent(BaseAgent):
    """对比新采集数据与最新历史快照，生成 ChangeEvent。"""

    async def run(self, product_id: int, new_data: dict) -> AgentResult:
        """分析数据变化，返回 ChangeEvent 列表。"""
        try:
            store_service = self.context.store_service
            latest = store_service.get_latest_snapshot(product_id)

            events: list[ChangeEvent] = []
            now = datetime.now(timezone.utc)

            if latest is None:
                # 首次快照，无历史对比
                return AgentResult(success=True, data={"events": [], "is_first": True})

            # 要对比的字段
            comparisons = [
                ("price_change", "price", lambda: float(latest.price) if latest.price else None),
                ("stock_change", "stock_status", lambda: latest.stock_status),
                ("bsr_change", "bsr", lambda: latest.bsr),
                ("rating_change", "rating", lambda: float(latest.rating) if latest.rating else None),
                ("review_change", "review_count", lambda: latest.review_count),
                ("listing_change", "title", lambda: latest.title),
            ]

            for event_type, field_name, get_old_value in comparisons:
                old_val = get_old_value()
                new_val = new_data.get(field_name)

                if old_val is None and new_val is None:
                    continue

                if old_val != new_val:
                    events.append(ChangeEvent(
                        product_id=product_id,
                        event_type=event_type,
                        field_name=field_name,
                        old_value=str(old_val) if old_val is not None else None,
                        new_value=str(new_val) if new_val is not None else None,
                        diff={"old": old_val, "new": new_val},
                        created_at=now,
                    ))

            # 保存事件
            for event in events:
                store_service.save_change_event(event)

            return AgentResult(success=True, data={
                "events": events,
                "is_first": False,
                "change_count": len(events),
            })

        except Exception as e:
            return AgentResult(success=False, error=str(e))
