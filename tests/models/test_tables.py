"""数据库模型测试。"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.database import Base
from models.tables import Store, Product, ProductSnapshot, ChangeEvent, MonitorRule


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


class TestStore:
    def test_create_store(self, db_session):
        store = Store(store_url="https://www.amazon.com/stores/page/XXX", store_name="Test Store")
        db_session.add(store)
        db_session.commit()
        assert store.id is not None
        assert store.store_name == "Test Store"


class TestProduct:
    def test_create_product(self, db_session):
        product = Product(asin="B0EXAMPLE", url="https://www.amazon.com/dp/B0EXAMPLE")
        db_session.add(product)
        db_session.commit()
        assert product.id is not None
        assert product.asin == "B0EXAMPLE"

    def test_product_unique_asin(self, db_session):
        p1 = Product(asin="B0TEST", url="https://www.amazon.com/dp/B0TEST")
        p2 = Product(asin="B0TEST", url="https://www.amazon.com/dp/B0TEST")
        db_session.add(p1)
        db_session.commit()
        db_session.add(p2)
        with pytest.raises(Exception):
            db_session.commit()


class TestMonitorRule:
    def test_create_rule(self, db_session):
        product = Product(asin="B0RULE", url="https://www.amazon.com/dp/B0RULE")
        db_session.add(product)
        db_session.flush()
        rule = MonitorRule(product_id=product.id, interval_minutes=60)
        db_session.add(rule)
        db_session.commit()
        assert rule.interval_minutes == 60
