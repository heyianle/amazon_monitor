"""数据库读写操作封装。"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from models.database import DatabaseManager
from models.tables import (
    ChangeEvent,
    MonitorRule,
    Product,
    ProductSnapshot,
    Store,
)


class StoreService:
    """数据访问服务，封装所有数据库操作。"""

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    # --- Store ---

    def get_or_create_store(self, store_url: str, store_name: str | None = None) -> Store:
        with self.db.session() as session:
            store = session.query(Store).filter_by(store_url=store_url).first()
            if store:
                return store
            store = Store(store_url=store_url, store_name=store_name)
            session.add(store)
            session.commit()
            session.refresh(store)
            return store

    # --- Product ---

    def get_or_create_product(
        self, asin: str, url: str, store_id: int | None = None,
    ) -> Product:
        with self.db.session() as session:
            product = session.query(Product).filter_by(asin=asin).first()
            if product:
                return product
            product = Product(asin=asin, url=url, store_id=store_id)
            session.add(product)
            session.commit()
            session.refresh(product)
            return product

    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        with self.db.session() as session:
            return session.query(Product).filter_by(id=product_id).first()

    def get_products_by_store(self, store_id: int) -> list[Product]:
        with self.db.session() as session:
            return session.query(Product).filter_by(store_id=store_id).all()

    # --- Snapshot ---

    def save_snapshot(self, product_id: int, data: dict) -> ProductSnapshot:
        with self.db.session() as session:
            snapshot = ProductSnapshot(
                product_id=product_id,
                price=Decimal(str(data["price"])) if data.get("price") is not None else None,
                currency=data.get("currency"),
                stock_status=data.get("stock_status"),
                bsr=data.get("bsr"),
                bsr_category=data.get("bsr_category"),
                rating=Decimal(str(data["rating"])) if data.get("rating") is not None else None,
                review_count=data.get("review_count"),
                title=data.get("title"),
                raw_data=data,
                snapshot_time=datetime.now(timezone.utc),
            )
            session.add(snapshot)
            session.commit()
            session.refresh(snapshot)
            return snapshot

    def get_latest_snapshot(self, product_id: int) -> Optional[ProductSnapshot]:
        with self.db.session() as session:
            return (
                session.query(ProductSnapshot)
                .filter_by(product_id=product_id)
                .order_by(ProductSnapshot.snapshot_time.desc())
                .first()
            )

    # --- ChangeEvent ---

    def save_change_event(self, event: ChangeEvent) -> ChangeEvent:
        with self.db.session() as session:
            session.add(event)
            session.commit()
            session.refresh(event)
            return event

    def get_unnotified_events(self) -> list[ChangeEvent]:
        with self.db.session() as session:
            return (
                session.query(ChangeEvent)
                .filter_by(notified=False)
                .order_by(ChangeEvent.created_at.asc())
                .all()
            )

    def mark_events_notified(self, event_ids: list[int]):
        with self.db.session() as session:
            session.query(ChangeEvent).filter(
                ChangeEvent.id.in_(event_ids)
            ).update({"notified": True})
            session.commit()

    # --- MonitorRule ---

    def create_rule(
        self,
        interval_minutes: int,
        product_id: int | None = None,
        store_id: int | None = None,
    ) -> MonitorRule:
        with self.db.session() as session:
            rule = MonitorRule(
                product_id=product_id,
                store_id=store_id,
                interval_minutes=interval_minutes,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            return rule

    def get_enabled_rules(self) -> list[MonitorRule]:
        with self.db.session() as session:
            return session.query(MonitorRule).filter_by(enabled=True).all()

    def get_rules_for_product(self, product_id: int) -> list[MonitorRule]:
        with self.db.session() as session:
            return session.query(MonitorRule).filter_by(product_id=product_id).all()
