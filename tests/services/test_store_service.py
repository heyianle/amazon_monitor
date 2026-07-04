"""StoreService 测试。"""

import pytest
from models.database import Base, DatabaseManager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from services.store_service import StoreService


@pytest.fixture
def db_manager():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    mgr = DatabaseManager.__new__(DatabaseManager)
    mgr.engine = engine
    mgr.session_factory = session_factory
    return mgr


@pytest.fixture
def service(db_manager):
    return StoreService(db_manager)


class TestStoreService:
    def test_get_or_create_store(self, service):
        store = service.get_or_create_store(
            "https://www.amazon.com/stores/page/XXX", "Test Store"
        )
        assert store.id is not None
        assert store.store_name == "Test Store"

        # 重复获取应返回同一记录
        store2 = service.get_or_create_store(
            "https://www.amazon.com/stores/page/XXX", "Test Store"
        )
        assert store2.id == store.id

    def test_get_or_create_product(self, service):
        product = service.get_or_create_product(
            "B0EXAMPLE", "https://www.amazon.com/dp/B0EXAMPLE"
        )
        assert product.id is not None
        assert product.asin == "B0EXAMPLE"

    def test_create_and_get_rule(self, service):
        product = service.get_or_create_product(
            "B0RULE", "https://www.amazon.com/dp/B0RULE"
        )
        rule = service.create_rule(product_id=product.id, interval_minutes=60)
        assert rule.interval_minutes == 60

        rules = service.get_enabled_rules()
        assert len(rules) >= 1
