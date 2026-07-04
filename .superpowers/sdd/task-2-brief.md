### Task 2: 鏁版嵁妯″瀷涓庢暟鎹簱灞?
**Files:**
- Create: `models/database.py`
- Create: `models/tables.py`
- Create: `alembic.ini`
- Create: `migrations/env.py`
- Create: `migrations/script.py.mako`
- Create: `migrations/versions/.gitkeep`
- Create: `tests/models/test_tables.py`

**Interfaces:**
- Consumes: `config.Settings`
- Produces: SQLAlchemy `Base`, `DatabaseManager`, ORM models锛坄Store`, `Product`, `ProductSnapshot`, `ChangeEvent`, `MonitorRule`锛?
- [ ] **Step 1: 鍐欏叆 models/database.py**

```python
"""鏁版嵁搴撳紩鎿庝笌浼氳瘽绠＄悊銆?""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


class DatabaseManager:
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, echo=False)
        self.session_factory = sessionmaker(bind=self.engine)

    def create_all(self):
        Base.metadata.create_all(self.engine)

    def drop_all(self):
        Base.metadata.drop_all(self.engine)

    def session(self):
        return self.session_factory()
```

- [ ] **Step 2: 鍐欏叆 models/tables.py**

```python
"""ORM 妯″瀷瀹氫箟銆?""

import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Decimal,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_url: Mapped[str] = mapped_column(String(2048), unique=True, nullable=False)
    store_name: Mapped[Optional[str]] = mapped_column(String(255))
    seller_id: Mapped[Optional[str]] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    products: Mapped[list["Product"]] = relationship(back_populates="store")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asin: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    store_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stores.id"))
    title: Mapped[Optional[str]] = mapped_column(String(512))
    brand: Mapped[Optional[str]] = mapped_column(String(255))
    category: Mapped[Optional[str]] = mapped_column(String(255))
    image_url: Mapped[Optional[str]] = mapped_column(String(2048))
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    store: Mapped[Optional["Store"]] = relationship(back_populates="products")
    snapshots: Mapped[list["ProductSnapshot"]] = relationship(back_populates="product")
    change_events: Mapped[list["ChangeEvent"]] = relationship(back_populates="product")
    monitor_rules: Mapped[list["MonitorRule"]] = relationship(back_populates="product")


class ProductSnapshot(Base):
    __tablename__ = "product_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    price: Mapped[Optional[Decimal]] = mapped_column(Decimal(10, 2))
    currency: Mapped[Optional[str]] = mapped_column(String(3))
    stock_status: Mapped[Optional[str]] = mapped_column(String(16))
    bsr: Mapped[Optional[int]] = mapped_column(Integer)
    bsr_category: Mapped[Optional[str]] = mapped_column(String(255))
    rating: Mapped[Optional[float]] = mapped_column(Decimal(3, 2))
    review_count: Mapped[Optional[int]] = mapped_column(Integer)
    title: Mapped[Optional[str]] = mapped_column(String(512))
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON)
    snapshot_time: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), index=True
    )

    product: Mapped["Product"] = relationship(back_populates="snapshots")


class ChangeEvent(Base):
    __tablename__ = "change_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    field_name: Mapped[Optional[str]] = mapped_column(String(64))
    old_value: Mapped[Optional[str]] = mapped_column(Text)
    new_value: Mapped[Optional[str]] = mapped_column(Text)
    diff: Mapped[Optional[dict]] = mapped_column(JSON)
    notified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    product: Mapped["Product"] = relationship(back_populates="change_events")


class MonitorRule(Base):
    __tablename__ = "monitor_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id"))
    store_id: Mapped[Optional[int]] = mapped_column(ForeignKey("stores.id"))
    interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=360)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    product: Mapped[Optional["Product"]] = relationship(back_populates="monitor_rules")
```

- [ ] **Step 3: 鍐欏叆 alembic.ini**

```ini
[alembic]
script_location = migrations
sqlalchemy.url = sqlite:///./amazon_monitor.db

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 4: 鍐欏叆 migrations/env.py**

```python
"""Alembic 鐜閰嶇疆銆?""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from models.database import Base
from models.tables import Store, Product, ProductSnapshot, ChangeEvent, MonitorRule  # noqa

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 5: 鍐欏叆 migrations/script.py.mako**

```mako
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
```

- [ ] **Step 6: 鐢熸垚鍒濆杩佺Щ**

```bash
cd amazon_monitor
alembic revision --autogenerate -m "initial models"
alembic upgrade head
```

- [ ] **Step 7: 鍐欏叆 tests/models/test_tables.py**

```python
"""鏁版嵁搴撴ā鍨嬫祴璇曘€?""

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
```

- [ ] **Step 8: 楠岃瘉娴嬭瘯閫氳繃骞舵彁浜?*

```bash
cd amazon_monitor
pytest tests/models/test_tables.py -v
git add -A
git commit -m "feat: add database models and alembic migration"
```

---
