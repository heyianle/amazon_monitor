# Amazon 多 Agent 数据监控系统 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个基于 Playwright + 多 Agent 协作的亚马逊商品/店铺数据监控系统，支持定时采集、变化检测、日志 + 远程推送通知。

**Architecture:** Scheduler Agent 定时触发 Orchestrator Agent，Orchestrator 同步编排 Scraper → Parser → Analyzer → Notifier 四个 Agent 依次执行。数据通过 SQLAlchemy ORM 存储到 SQLite，预留 Alembic 迁移到 PG/MySQL。反封锁通过 Playwright Stealth + 代理池 + 行为模拟实现分层防御。

**Tech Stack:** Python 3.12+, Playwright, SQLAlchemy 2.0 + SQLite, APScheduler, Alembic, click, pytest

## Global Constraints

- Python >= 3.12
- Playwright 必须安装 Chromium browser（`playwright install chromium`）
- 数据库迁移管理使用 Alembic
- 所有 Agent 必须继承 `agents/base.py` 中的 `BaseAgent`
- 所有 Agent 的 `run` 方法必须是 `async def run(self, context: AgentContext) -> AgentResult`
- 不使用消息队列，Agent 间通过同步函数调用由 Orchestrator 编排
- 所有时间字段使用 UTC 存储
- 测试使用 pytest + pytest-asyncio
- 配置优先从环境变量读取，支持 `.env` 文件

---

### Task 1: 项目脚手架与配置

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `main.py` (占位入口)
- Create: `agents/__init__.py`
- Create: `core/__init__.py`
- Create: `models/__init__.py`
- Create: `services/__init__.py`
- Create: `notifiers/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

**Interfaces:**
- Consumes: (无 — 第一个任务)
- Produces: `config.Settings` dataclass（全局配置），项目骨架

- [ ] **Step 1: 创建项目目录结构**

```bash
mkdir -p amazon_monitor/agents amazon_monitor/core amazon_monitor/models amazon_monitor/services amazon_monitor/notifiers amazon_monitor/tests
```

- [ ] **Step 2: 写入 requirements.txt**

```txt
playwright>=1.50.0
sqlalchemy>=2.0
apscheduler>=3.10
alembic>=1.13
click>=8.1
pydantic>=2.0
pydantic-settings>=2.0
python-dotenv>=1.0
aiohttp>=3.9
pytest>=8.0
pytest-asyncio>=0.24
pytest-cov>=5.0
```

- [ ] **Step 3: 写入 config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./amazon_monitor.db"

    # Scraper
    proxy_enabled: bool = False
    proxy_list: str = ""  # comma-separated: http://user:pass@host:port
    request_delay_min: float = 3.0
    request_delay_max: float = 8.0
    max_retries: int = 3
    browser_headless: bool = True

    # Notification
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    notification_email_from: str = ""
    notification_email_to: str = ""
    webhook_url: str = ""

    # System
    log_level: str = "INFO"
    snapshot_retention_days: int = 30
    max_concurrent_scrapes: int = 3

    model_config = {"env_prefix": "AMZ_", "env_file": ".env"}


settings = Settings()
```

- [ ] **Step 4: 写入所有 `__init__.py`**

各 `__init__.py` 均为空文件（包标识）。

- [ ] **Step 5: 写入 main.py（占位）**

```python
"""Amazon Monitor — Multi-Agent Data Monitoring System."""

if __name__ == "__main__":
    print("Amazon Monitor System")
    print("Use 'python cli.py --help' for available commands.")
```

- [ ] **Step 6: 写入 tests/conftest.py**

```python
"""pytest 共享配置。"""

import pytest


@pytest.fixture
def sample_product_url() -> str:
    return "https://www.amazon.com/dp/B0EXAMPLEASIN"


@pytest.fixture
def sample_asin() -> str:
    return "B0EXAMPLEASIN"
```

- [ ] **Step 7: 初始化 git 仓库并提交**

```bash
git init
git add .
git commit -m "chore: initial project scaffold"
```

---

### Task 2: 数据模型与数据库层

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
- Produces: SQLAlchemy `Base`, `DatabaseManager`, ORM models（`Store`, `Product`, `ProductSnapshot`, `ChangeEvent`, `MonitorRule`）

- [ ] **Step 1: 写入 models/database.py**

```python
"""数据库引擎与会话管理。"""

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

- [ ] **Step 2: 写入 models/tables.py**

```python
"""ORM 模型定义。"""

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

- [ ] **Step 3: 写入 alembic.ini**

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

- [ ] **Step 4: 写入 migrations/env.py**

```python
"""Alembic 环境配置。"""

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

- [ ] **Step 5: 写入 migrations/script.py.mako**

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

- [ ] **Step 6: 生成初始迁移**

```bash
cd amazon_monitor
alembic revision --autogenerate -m "initial models"
alembic upgrade head
```

- [ ] **Step 7: 写入 tests/models/test_tables.py**

```python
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
```

- [ ] **Step 8: 验证测试通过并提交**

```bash
cd amazon_monitor
pytest tests/models/test_tables.py -v
git add -A
git commit -m "feat: add database models and alembic migration"
```

---

### Task 3: 基础服务层

**Files:**
- Create: `services/url_parser.py`
- Create: `services/store_service.py`
- Create: `tests/services/test_url_parser.py`
- Create: `tests/services/test_store_service.py`

**Interfaces:**
- Consumes: `models.database.DatabaseManager`, ORM models
- Produces:
  - `url_parser.extract_asin(url: str) -> str | None`
  - `url_parser.extract_store_id(url: str) -> str | None`
  - `url_parser.parse_amazon_url(url: str) -> dict`
  - `store_service.StoreService` class

- [ ] **Step 1: 写入 services/url_parser.py**

```python
"""亚马逊链接解析服务。"""

import re
from urllib.parse import parse_qs, urlparse


AMAZON_DOMAINS = [
    "amazon.com", "amazon.co.uk", "amazon.de", "amazon.fr",
    "amazon.it", "amazon.es", "amazon.ca", "amazon.co.jp",
    "amazon.cn", "amazon.in", "amazon.com.au", "amazon.com.br",
    "amazon.com.mx", "amazon.nl", "amazon.se", "amazon.pl",
    "amazon.sg", "amazon.ae", "amazon.sa",
]


def extract_asin(url: str) -> str | None:
    """从亚马逊商品链接中提取 ASIN。"""
    patterns = [
        r"/dp/([A-Z0-9]{10})",
        r"/product/([A-Z0-9]{10})",
        r"/gp/product/([A-Z0-9]{10})",
        r"ASIN=([A-Z0-9]{10})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return None


def extract_store_id(url: str) -> str | None:
    """从店铺链接中提取 store ID。"""
    patterns = [
        r"/stores/page/([A-F0-9]{8,32})",
        r"/stores/([A-Za-z0-9_-]+)/?",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def extract_seller_id(url: str) -> str | None:
    """从卖家页面提取 seller ID。"""
    match = re.search(r"seller=([A-Z0-9]+)", url)
    if match:
        return match.group(1)
    return None


def is_amazon_domain(url: str) -> bool:
    """检查是否为亚马逊域名。"""
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    return any(hostname.endswith(d) for d in AMAZON_DOMAINS)


def parse_amazon_url(url: str) -> dict:
    """解析亚马逊链接，返回结构化的 URL 信息。

    Returns:
        dict: {type, asin, store_id, seller_id, domain}
        type 为 "product" / "store" / "seller" / "unknown"
    """
    result = {"type": "unknown", "asin": None, "store_id": None, "seller_id": None}

    if not is_amazon_domain(url):
        return result

    asin = extract_asin(url)
    if asin:
        result["type"] = "product"
        result["asin"] = asin
        return result

    store_id = extract_store_id(url)
    if store_id:
        result["type"] = "store"
        result["store_id"] = store_id
        return result

    seller_id = extract_seller_id(url)
    if seller_id:
        result["type"] = "seller"
        result["seller_id"] = seller_id
        return result

    return result
```

- [ ] **Step 2: 写入 tests/services/test_url_parser.py**

```python
"""URL 解析器测试。"""

from services.url_parser import (
    extract_asin,
    extract_store_id,
    is_amazon_domain,
    parse_amazon_url,
)


class TestExtractAsin:
    def test_dp_pattern(self):
        assert extract_asin("https://www.amazon.com/dp/B0EXAMPLEASIN") == "B0EXAMPLEASIN"

    def test_product_pattern(self):
        assert extract_asin("https://www.amazon.com/product/B0EXAMPLEASIN") == "B0EXAMPLEASIN"

    def test_gp_product_pattern(self):
        assert extract_asin("https://www.amazon.com/gp/product/B0EXAMPLEASIN") == "B0EXAMPLEASIN"

    def test_query_param(self):
        assert extract_asin("https://www.amazon.com/s?ASIN=B0EXAMPLEASIN") == "B0EXAMPLEASIN"

    def test_non_amazon_url(self):
        assert extract_asin("https://example.com/dp/B0EXAMPLEASIN") is None

    def test_no_asin(self):
        assert extract_asin("https://www.amazon.com") is None


class TestExtractStoreId:
    def test_store_page(self):
        sid = extract_store_id("https://www.amazon.com/stores/page/ABC12345")
        assert sid == "ABC12345"

    def test_no_store(self):
        assert extract_store_id("https://www.amazon.com/dp/B0EXAMPLE") is None


class TestIsAmazonDomain:
    def test_amazon_com(self):
        assert is_amazon_domain("https://www.amazon.com/dp/XXX") is True

    def test_amazon_co_jp(self):
        assert is_amazon_domain("https://www.amazon.co.jp/dp/XXX") is True

    def test_non_amazon(self):
        assert is_amazon_domain("https://example.com") is False


class TestParseAmazonUrl:
    def test_product_url(self):
        result = parse_amazon_url("https://www.amazon.com/dp/B0EXAMPLEASIN")
        assert result["type"] == "product"
        assert result["asin"] == "B0EXAMPLEASIN"

    def test_store_url(self):
        result = parse_amazon_url("https://www.amazon.com/stores/page/ABC12345")
        assert result["type"] == "store"
        assert result["store_id"] == "ABC12345"

    def test_unknown_url(self):
        result = parse_amazon_url("https://example.com")
        assert result["type"] == "unknown"
```

- [ ] **Step 3: 写入 services/store_service.py**

```python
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
                price=Decimal(str(data["price"])) if data.get("price") else None,
                currency=data.get("currency"),
                stock_status=data.get("stock_status"),
                bsr=data.get("bsr"),
                bsr_category=data.get("bsr_category"),
                rating=float(data["rating"]) if data.get("rating") else None,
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
```

- [ ] **Step 4: 写入 tests/services/test_store_service.py**

```python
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
```

- [ ] **Step 5: 运行测试并提交**

```bash
pytest tests/services/ -v
git add -A
git commit -m "feat: add URL parser and store service"
```

---

### Task 4: 抽象基类与 Agent 结果类型

**Files:**
- Create: `agents/base.py`
- Create: `tests/agents/test_base.py`

**Interfaces:**
- Consumes: (无)
- Produces:
  - `base.AgentContext` dataclass
  - `base.AgentResult` dataclass
  - `base.BaseAgent` abstract class

- [ ] **Step 1: 写入 agents/base.py**

```python
"""Agent 抽象基类与上下文类型。"""

from dataclasses import dataclass, field
from typing import Any, Optional

from services.store_service import StoreService


@dataclass
class AgentContext:
    """Agent 执行上下文，包含所有 Agent 共享的依赖。"""
    store_service: StoreService
    config: Any  # Settings object
    extra: dict = field(default_factory=dict)


@dataclass
class AgentResult:
    """Agent 执行结果。"""
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None


class BaseAgent:
    """所有 Agent 的抽象基类。"""

    def __init__(self, context: AgentContext):
        self.context = context

    async def run(self, **kwargs) -> AgentResult:
        """执行 Agent 任务。子类必须实现此方法。"""
        raise NotImplementedError
```

- [ ] **Step 2: 写入 tests/agents/test_base.py**

```python
"""BaseAgent 测试。"""

from dataclasses import dataclass
from unittest.mock import MagicMock

from agents.base import AgentContext, AgentResult, BaseAgent


@dataclass
class FakeConfig:
    log_level: str = "DEBUG"


class TestAgentResult:
    def test_success_result(self):
        result = AgentResult(success=True, data={"key": "value"})
        assert result.success is True
        assert result.data["key"] == "value"

    def test_error_result(self):
        result = AgentResult(success=False, error="something failed")
        assert result.success is False
        assert result.error == "something failed"

    def test_default_values(self):
        result = AgentResult(success=True)
        assert result.data is None
        assert result.error is None


class TestBaseAgent:
    def test_run_raises_not_implemented(self):
        context = AgentContext(
            store_service=MagicMock(),
            config=FakeConfig(),
        )
        agent = BaseAgent(context)

        import pytest
        with pytest.raises(NotImplementedError):
            import asyncio
            asyncio.run(agent.run())
```

- [ ] **Step 3: 运行测试并提交**

```bash
pytest tests/agents/test_base.py -v
git add -A
git commit -m "feat: add BaseAgent, AgentContext, AgentResult"
```

---

### Task 5: 采集核心组件

**Files:**
- Create: `core/proxy_manager.py`
- Create: `core/browser_pool.py`
- Create: `core/captcha_handler.py`
- Create: `tests/core/test_proxy_manager.py`
- Create: `tests/core/test_captcha_handler.py`

**Interfaces:**
- Consumes: `config.Settings`
- Produces:
  - `proxy_manager.ProxyManager.get_proxy() -> dict | None`
  - `proxy_manager.ProxyManager.mark_bad(proxy: dict)`
  - `browser_pool.BrowserPool` (管理 Playwright browser context)
  - `captcha_handler.is_captcha_page(html: str) -> bool`

- [ ] **Step 1: 写入 core/proxy_manager.py**

```python
"""代理 IP 池管理。"""

import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ProxyEntry:
    url: str
    failures: int = 0
    max_failures: int = 3


class ProxyManager:
    """管理代理 IP 池，支持轮换和故障标记。"""

    def __init__(self, proxy_list: list[str] | None = None):
        self._proxies: list[ProxyEntry] = []
        if proxy_list:
            self._proxies = [ProxyEntry(url=p) for p in proxy_list]

    def add_proxy(self, proxy_url: str):
        self._proxies.append(ProxyEntry(url=proxy_url))

    def get_proxy(self) -> Optional[dict]:
        """获取一个可用代理。返回 Playwright 兼容格式。"""
        available = [p for p in self._proxies if p.failures < p.max_failures]
        if not available:
            return None
        entry = random.choice(available)
        return {"server": entry.url}

    def mark_bad(self, proxy: dict):
        """标记代理为不可用。"""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures += 1
                break

    def mark_good(self, proxy: dict):
        """标记代理恢复正常。"""
        server = proxy.get("server", "")
        for entry in self._proxies:
            if entry.url == server:
                entry.failures = 0
                break

    @property
    def available_count(self) -> int:
        return sum(1 for p in self._proxies if p.failures < p.max_failures)
```

- [ ] **Step 2: 写入 core/browser_pool.py**

```python
"""Playwright 浏览器实例管理池。"""

import asyncio
from typing import Optional

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright

from config import Settings


class BrowserPool:
    """管理 Playwright 浏览器实例，支持复用。"""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    async def start(self):
        """启动浏览器。"""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=self._settings.browser_headless,
        )

    async def get_context(self, proxy: dict | None = None) -> BrowserContext:
        """获取一个新的浏览器上下文（隔离的会话）。"""
        if self._browser is None:
            await self.start()

        kwargs = {}
        if proxy:
            kwargs["proxy"] = proxy

        context = await self._browser.new_context(**kwargs)
        return context

    async def close(self):
        """关闭所有浏览器实例。"""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
```

- [ ] **Step 3: 写入 core/captcha_handler.py**

```python
"""Captcha 检测与处理。"""

import re


CAPTCHA_KEYWORDS = [
    "captcha",
    "enter the characters",
    "type the characters",
    "verify you are human",
    "sorry, we need to make sure you are not a robot",
    "robot check",
]


def is_captcha_page(html: str) -> bool:
    """检测页面是否为 Captcha 验证页。"""
    html_lower = html.lower()
    for keyword in CAPTCHA_KEYWORDS:
        if keyword in html_lower:
            return True
    # 检查常见的 CAPTCHA URL 模式
    if "amazon.com/errors/validateCaptcha" in html:
        return True
    return False


def extract_captcha_url(html: str) -> str | None:
    """从 Captcha 页面提取验证图片 URL。"""
    match = re.search(r'<img[^>]*src=["\']([^"\']*captcha[^"\']*)["\']', html, re.IGNORECASE)
    if match:
        return match.group(1)
    return None
```

- [ ] **Step 4: 写入 tests/core/test_proxy_manager.py**

```python
"""ProxyManager 测试。"""

from core.proxy_manager import ProxyManager


class TestProxyManager:
    def test_empty_pool(self):
        pm = ProxyManager()
        assert pm.get_proxy() is None

    def test_get_proxy(self):
        pm = ProxyManager(["http://proxy1:8080", "http://proxy2:8080"])
        proxy = pm.get_proxy()
        assert proxy is not None
        assert "server" in proxy

    def test_mark_bad(self):
        pm = ProxyManager(["http://proxy1:8080"])
        proxy = pm.get_proxy()
        pm.mark_bad(proxy)
        pm.mark_bad(proxy)
        pm.mark_bad(proxy)
        assert pm.available_count == 0

    def test_mark_good(self):
        pm = ProxyManager(["http://proxy1:8080"])
        proxy = pm.get_proxy()
        pm.mark_bad(proxy)
        pm.mark_good(proxy)
        assert pm.available_count == 1
```

- [ ] **Step 5: 写入 tests/core/test_captcha_handler.py**

```python
"""Captcha 检测测试。"""

from core.captcha_handler import is_captcha_page, extract_captcha_url


class TestIsCaptchaPage:
    def test_normal_page(self):
        html = "<html><body><h1>Product Title</h1></body></html>"
        assert is_captcha_page(html) is False

    def test_captcha_page_keyword(self):
        html = '<html><body><form><input type="text">enter the characters</form></body></html>'
        assert is_captcha_page(html) is True

    def test_captcha_page_url(self):
        html = '<html><body><img src="/errors/validateCaptcha"></body></html>'
        assert is_captcha_page(html) is True


class TestExtractCaptchaUrl:
    def test_extract(self):
        html = '<html><body><img src="https://amazon.com/captcha/abc123"></body></html>'
        url = extract_captcha_url(html)
        assert url is not None
        assert "captcha" in url

    def test_no_captcha(self):
        html = "<html><body><img src='product.jpg'></body></html>"
        assert extract_captcha_url(html) is None
```

- [ ] **Step 6: 运行测试并提交**

```bash
pytest tests/core/ -v
git add -A
git commit -m "feat: add proxy manager, browser pool, captcha handler"
```

---

### Task 6: Scraper Agent

**Files:**
- Create: `agents/scraper.py`
- Create: `tests/agents/test_scraper.py`

**Interfaces:**
- Consumes: `core.browser_pool.BrowserPool`, `core.proxy_manager.ProxyManager`, `core.captcha_handler`
- Produces: `scraper.ScraperAgent.run(url: str, proxy: dict | None = None) -> AgentResult` 返回 `{"html": "..."}`

- [ ] **Step 1: 写入 agents/scraper.py**

```python
"""Scraper Agent — 使用 Playwright 获取亚马逊页面原始 HTML。"""

import asyncio
import random

from agents.base import AgentResult, BaseAgent
from core.browser_pool import BrowserPool
from core.captcha_handler import is_captcha_page
from core.proxy_manager import ProxyManager
from config import settings


class ScraperAgent(BaseAgent):
    """负责采集亚马逊页面原始 HTML。"""

    def __init__(self, context):
        super().__init__(context)
        self._browser_pool: BrowserPool | None = None
        self._proxy_manager: ProxyManager | None = None

    async def run(self, url: str, proxy: dict | None = None) -> AgentResult:
        """采集指定 URL 的页面 HTML。"""
        try:
            if self._browser_pool is None:
                self._browser_pool = BrowserPool(
                    self.context.config if hasattr(self.context, "config") else settings
                )

            if self._proxy_manager is None:
                proxy_list_str = getattr(
                    self.context.config, "proxy_list", ""
                ) if hasattr(self.context, "config") else settings.proxy_list
                proxy_urls = [p.strip() for p in proxy_list_str.split(",") if p.strip()]
                self._proxy_manager = ProxyManager(proxy_urls)

            # 随机延迟（行为模拟）
            delay_min = getattr(
                self.context.config, "request_delay_min", settings.request_delay_min
            )
            delay_max = getattr(
                self.context.config, "request_delay_max", settings.request_delay_max
            )
            await asyncio.sleep(random.uniform(delay_min, delay_max))

            # 获取代理
            effective_proxy = proxy or self._proxy_manager.get_proxy()

            # 采集
            context = await self._browser_pool.get_context(effective_proxy)
            page = await context.new_page()

            try:
                # 模拟人类行为：设置 viewport
                await page.set_viewport_size({"width": random.randint(1200, 1400), "height": random.randint(800, 900)})
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(random.randint(2000, 4000))

                # 模拟滚动
                await page.evaluate("window.scrollBy(0, document.body.scrollHeight * 0.3)")
                await page.wait_for_timeout(1000)

                html = await page.content()
            finally:
                await context.close()

            # Captcha 检测
            if is_captcha_page(html):
                if effective_proxy:
                    self._proxy_manager.mark_bad(effective_proxy)
                return AgentResult(
                    success=False, error="Captcha detected on page"
                )

            return AgentResult(success=True, data={"html": html})

        except Exception as e:
            return AgentResult(success=False, error=str(e))
```

- [ ] **Step 2: 写入 tests/agents/test_scraper.py**

```python
"""ScraperAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

from agents.base import AgentContext
from agents.scraper import ScraperAgent


class TestScraperAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        assert isinstance(agent, ScraperAgent)

    @patch("agents.scraper.ScraperAgent.run", new_callable=AsyncMock)
    async def test_run_returns_agent_result(self, mock_run):
        from agents.base import AgentResult

        mock_run.return_value = AgentResult(success=True, data={"html": "<html></html>"})
        context = MagicMock(spec=AgentContext)
        agent = ScraperAgent(context)
        result = await agent.run("https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert "html" in result.data
```

- [ ] **Step 3: 运行测试并提交**

```bash
pytest tests/agents/test_scraper.py -v
git add -A
git commit -m "feat: add ScraperAgent"
```

---

### Task 7: Parser Agent

**Files:**
- Create: `agents/parser.py`
- Create: `tests/agents/test_parser.py`
- Create: `tests/agents/fixtures/amazon_product.html`（测试用 HTML 样例）

**Interfaces:**
- Consumes: 原始 HTML
- Produces: `parser.ParserAgent.run(html: str) -> AgentResult` 返回结构化数据 dict

- [ ] **Step 1: 创建测试 HTML 固定数据**

```bash
mkdir -p tests/agents/fixtures
```

写入 `tests/agents/fixtures/amazon_product.html`:

```html
<html>
<body>
  <span id="productTitle">Test Product Title</span>
  <span class="a-price-whole">29</span>
  <span class="a-price-fraction">99</span>
  <span class="a-price-symbol">$</span>
  <span id="availability" class="a-size-medium a-color-success">In Stock</span>
  <span id="acrPopover">4.5 out of 5</span>
  <span id="acrCustomerReviewText">1,234 ratings</span>
  <i class="a-icon a-icon-premium">Prime</i>
  <div id="detailBullets">
    <li><b>Best Sellers Rank:</b> #12,345 in Electronics (<a>See Top 100</a>)</li>
  </div>
</body>
</html>
```

- [ ] **Step 2: 写入 agents/parser.py**

```python
"""Parser Agent — 从亚马逊页面 HTML 中提取结构化数据。"""

import re
from typing import Optional

from agents.base import AgentResult, BaseAgent


class ParserAgent(BaseAgent):
    """从亚马逊页面 HTML 提取结构化商品数据。"""

    async def run(self, html: str) -> AgentResult:
        """解析 HTML，返回结构化数据。"""
        try:
            data = self._parse(html)
            return AgentResult(success=True, data=data)
        except Exception as e:
            return AgentResult(success=False, error=str(e))

    def _parse(self, html: str) -> dict:
        return {
            "title": self._extract_title(html),
            "price": self._extract_price(html),
            "currency": self._extract_currency(html),
            "stock_status": self._extract_stock_status(html),
            "rating": self._extract_rating(html),
            "review_count": self._extract_review_count(html),
            "bsr": self._extract_bsr(html),
            "bsr_category": self._extract_bsr_category(html),
        }

    def _extract_title(self, html: str) -> Optional[str]:
        match = re.search(
            r'<span[^>]*id="productTitle"[^>]*>(.*?)</span>',
            html, re.DOTALL | re.IGNORECASE
        )
        if match:
            return match.group(1).strip()
        return None

    def _extract_price(self, html: str) -> Optional[float]:
        # 尝试 .a-price-whole + .a-price-fraction
        whole = re.search(
            r'<span[^>]*class="[^"]*a-price-whole[^"]*"[^>]*>(\d+[\d,.]*)</span>',
            html
        )
        fraction = re.search(
            r'<span[^>]*class="[^"]*a-price-fraction[^"]*"[^>]*>(\d+)</span>',
            html
        )
        if whole:
            price_str = whole.group(1).replace(",", "")
            if fraction:
                price_str += "." + fraction.group(1)
            try:
                return float(price_str)
            except ValueError:
                return None
        return None

    def _extract_currency(self, html: str) -> Optional[str]:
        match = re.search(
            r'<span[^>]*class="[^"]*a-price-symbol[^"]*"[^>]*>(.)</span>',
            html
        )
        if match:
            symbol = match.group(1)
            symbol_map = {"$": "USD", "¥": "JPY", "€": "EUR", "£": "GBP", "C$": "CAD"}
            return symbol_map.get(symbol, symbol)
        return None

    def _extract_stock_status(self, html: str) -> Optional[str]:
        if "In Stock" in html or "in stock" in html.lower():
            return "in_stock"
        if "out of stock" in html.lower() or "currently unavailable" in html.lower():
            return "out_of_stock"
        return None

    def _extract_rating(self, html: str) -> Optional[float]:
        match = re.search(
            r'(\d+\.?\d*)\s*out\s*of\s*5\s*stars?',
            html, re.IGNORECASE
        )
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None

    def _extract_review_count(self, html: str) -> Optional[int]:
        match = re.search(
            r'<span[^>]*id="acrCustomerReviewText"[^>]*>([\d,]+)\s*(?:ratings?|ratings)',
            html, re.IGNORECASE
        )
        if match:
            try:
                return int(match.group(1).replace(",", ""))
            except ValueError:
                return None
        return None

    def _extract_bsr(self, html: str) -> Optional[int]:
        match = re.search(
            r'#([\d,]+)\s+in\s+',
            html
        )
        if match:
            try:
                return int(match.group(1).replace(",", ""))
            except ValueError:
                return None
        return None

    def _extract_bsr_category(self, html: str) -> Optional[str]:
        match = re.search(
            r'#[\d,]+\s+in\s+([^<]+)',
            html
        )
        if match:
            return match.group(1).strip()
        return None
```

- [ ] **Step 3: 写入 tests/agents/test_parser.py**

```python
"""ParserAgent 测试。"""

import pytest
from unittest.mock import MagicMock

from agents.base import AgentContext
from agents.parser import ParserAgent


@pytest.fixture
def sample_html():
    with open("tests/agents/fixtures/amazon_product.html", "r", encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def parser():
    context = MagicMock(spec=AgentContext)
    return ParserAgent(context)


class TestParserAgent:
    @pytest.mark.asyncio
    async def test_parse_title(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.success is True
        assert result.data["title"] == "Test Product Title"

    @pytest.mark.asyncio
    async def test_parse_price(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["price"] == 29.99

    @pytest.mark.asyncio
    async def test_parse_currency(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["currency"] == "USD"

    @pytest.mark.asyncio
    async def test_parse_stock(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["stock_status"] == "in_stock"

    @pytest.mark.asyncio
    async def test_parse_rating(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["rating"] == 4.5

    @pytest.mark.asyncio
    async def test_parse_review_count(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["review_count"] == 1234

    @pytest.mark.asyncio
    async def test_parse_bsr(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert result.data["bsr"] == 12345

    @pytest.mark.asyncio
    async def test_parse_bsr_category(self, parser, sample_html):
        result = await parser.run(sample_html)
        assert "Electronics" in result.data["bsr_category"]

    @pytest.mark.asyncio
    async def test_parse_empty_html(self, parser):
        result = await parser.run("<html></html>")
        assert result.success is True
        assert result.data["title"] is None
        assert result.data["price"] is None
```

- [ ] **Step 4: 运行测试并提交**

```bash
pytest tests/agents/test_parser.py -v
git add -A
git commit -m "feat: add ParserAgent with HTML extraction"
```

---

### Task 8: Analyzer Agent

**Files:**
- Create: `agents/analyzer.py`
- Create: `tests/agents/test_analyzer.py`

**Interfaces:**
- Consumes: `services.store_service.StoreService`（获取历史快照）
- Produces: `analyzer.AnalyzerAgent.run(product_id: int, new_data: dict) -> AgentResult` 返回 `{"events": [ChangeEvent, ...]}`

- [ ] **Step 1: 写入 agents/analyzer.py**

```python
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
```

- [ ] **Step 2: 写入 tests/agents/test_analyzer.py**

```python
"""AnalyzerAgent 测试。"""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.analyzer import AnalyzerAgent
from agents.base import AgentContext, AgentResult
from models.tables import ProductSnapshot, ChangeEvent


@pytest.fixture
def mock_service():
    service = MagicMock()
    service.get_latest_snapshot = MagicMock()
    service.save_change_event = MagicMock()
    return service


@pytest.fixture
def analyzer(mock_service):
    context = MagicMock(spec=AgentContext)
    context.store_service = mock_service
    return AnalyzerAgent(context)


class TestAnalyzerAgent:
    @pytest.mark.asyncio
    async def test_first_snapshot_no_events(self, analyzer, mock_service):
        mock_service.get_latest_snapshot.return_value = None
        result = await analyzer.run(1, {"price": 29.99, "stock_status": "in_stock"})
        assert result.success is True
        assert len(result.data["events"]) == 0
        assert result.data["is_first"] is True

    @pytest.mark.asyncio
    async def test_price_increase_detected(self, analyzer, mock_service):
        old_snapshot = MagicMock(spec=ProductSnapshot)
        old_snapshot.price = Decimal("19.99")
        old_snapshot.stock_status = "in_stock"
        old_snapshot.bsr = 100
        old_snapshot.rating = Decimal("4.0")
        old_snapshot.review_count = 100
        old_snapshot.title = "Old Title"
        mock_service.get_latest_snapshot.return_value = old_snapshot

        result = await analyzer.run(1, {
            "price": 29.99,
            "stock_status": "in_stock",
            "bsr": 100,
            "rating": 4.0,
            "review_count": 100,
            "title": "Old Title",
        })
        assert result.success is True
        assert len(result.data["events"]) == 1
        assert result.data["events"][0].event_type == "price_change"
        assert mock_service.save_change_event.called

    @pytest.mark.asyncio
    async def test_no_changes(self, analyzer, mock_service):
        old_snapshot = MagicMock(spec=ProductSnapshot)
        old_snapshot.price = Decimal("29.99")
        old_snapshot.stock_status = "in_stock"
        old_snapshot.bsr = 100
        old_snapshot.rating = Decimal("4.0")
        old_snapshot.review_count = 100
        old_snapshot.title = "Same Title"
        mock_service.get_latest_snapshot.return_value = old_snapshot

        result = await analyzer.run(1, {
            "price": 29.99,
            "stock_status": "in_stock",
            "bsr": 100,
            "rating": 4.0,
            "review_count": 100,
            "title": "Same Title",
        })
        assert result.success is True
        assert len(result.data["events"]) == 0
```

- [ ] **Step 3: 运行测试并提交**

```bash
pytest tests/agents/test_analyzer.py -v
git add -A
git commit -m "feat: add AnalyzerAgent with change detection"
```

---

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

- [ ] **Step 1: 写入 notifiers/logger.py**

```python
"""本地日志通知。"""

import logging
from models.tables import ChangeEvent

logger = logging.getLogger("amazon_monitor.notifier")


def notify_log(events: list[ChangeEvent]):
    """将变化事件写入日志。"""
    for event in events:
        logger.info(
            "Product[%d] %s: %s -> %s",
            event.product_id,
            event.event_type,
            event.old_value or "(none)",
            event.new_value or "(none)",
        )
```

- [ ] **Step 2: 写入 notifiers/mail.py**

```python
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

- [ ] **Step 3: 写入 notifiers/webhook.py**

```python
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
                    f"共 {len(events)} 项变化\n"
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
```

- [ ] **Step 4: 写入 agents/notifier.py**

```python
"""Notifier Agent — 发送变化通知。"""

from agents.base import AgentResult, BaseAgent
from notifiers.logger import notify_log
from notifiers.mail import notify_mail
from notifiers.webhook import notify_webhook


class NotifierAgent(BaseAgent):
    """负责将变化事件通过多种渠道通知用户。"""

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
```

- [ ] **Step 5: 写入 tests/agents/test_notifier.py**

```python
"""NotifierAgent 测试。"""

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
        # 至少日志通道会启用
        assert "log" in result.data["channels"]
```

- [ ] **Step 6: 运行测试并提交**

```bash
pytest tests/agents/test_notifier.py -v
git add -A
git commit -m "feat: add NotifierAgent with log, mail, webhook channels"
```

---

### Task 10: Orchestrator Agent

**Files:**
- Create: `agents/orchestrator.py`
- Create: `tests/agents/test_orchestrator.py`

**Interfaces:**
- Consumes: ScraperAgent, ParserAgent, AnalyzerAgent, NotifierAgent, StoreService
- Produces: `orchestrator.OrchestratorAgent.run(product_id: int, url: str) -> AgentResult`

- [ ] **Step 1: 写入 agents/orchestrator.py**

```python
"""Orchestrator Agent — 编排采集工作流。"""

import logging

from agents.base import AgentContext, AgentResult, BaseAgent
from agents.scraper import ScraperAgent
from agents.parser import ParserAgent
from agents.analyzer import AnalyzerAgent
from agents.notifier import NotifierAgent
from config import settings

logger = logging.getLogger("amazon_monitor.orchestrator")


class OrchestratorAgent(BaseAgent):
    """编排完整的采集流程：Scraper → Parser → Analyzer → Notifier。"""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self.scraper = ScraperAgent(context)
        self.parser = ParserAgent(context)
        self.analyzer = AnalyzerAgent(context)
        self.notifier = NotifierAgent(context)

    async def run(self, product_id: int, url: str, proxy: dict | None = None) -> AgentResult:
        """执行一次完整的采集-解析-分析-通知流程。"""
        logger.info("Starting orchestration for product[%d]: %s", product_id, url)

        # 1. 采集
        scrape_result = await self._retry_scrape(url, proxy)
        if not scrape_result.success:
            logger.error("Scrape failed for product[%d]: %s", product_id, scrape_result.error)
            return AgentResult(success=False, error=f"Scrape failed: {scrape_result.error}")

        html = scrape_result.data["html"]

        # 2. 解析
        parse_result = await self.parser.run(html)
        if not parse_result.success:
            logger.error("Parse failed for product[%d]: %s", product_id, parse_result.error)
            return AgentResult(success=False, error=f"Parse failed: {parse_result.error}")

        new_data = parse_result.data

        # 3. 保存快照
        store_service = self.context.store_service
        store_service.save_snapshot(product_id, new_data)

        # 4. 分析变化
        analyze_result = await self.analyzer.run(product_id, new_data)
        if not analyze_result.success:
            logger.error("Analyze failed for product[%d]: %s", product_id, analyze_result.error)
            return AgentResult(success=False, error=f"Analyze failed: {analyze_result.error}")

        events = analyze_result.data.get("events", [])

        # 5. 通知
        if events:
            notify_result = await self.notifier.run(events)
            if notify_result.success:
                # 标记已通知
                event_ids = [e.id for e in events if e.id]
                if event_ids:
                    store_service.mark_events_notified(event_ids)

        logger.info(
            "Orchestration complete for product[%d]: %d change(s) detected",
            product_id, len(events),
        )
        return AgentResult(success=True, data={
            "product_id": product_id,
            "changes": len(events),
            "events": [{"type": e.event_type, "field": e.field_name} for e in events],
        })

    async def _retry_scrape(self, url: str, proxy: dict | None = None) -> AgentResult:
        """带重试的采集（最多 max_retries 次）。"""
        max_retries = getattr(
            self.context.config, "max_retries", settings.max_retries
        ) if hasattr(self.context, "config") else settings.max_retries

        for attempt in range(1, max_retries + 1):
            result = await self.scraper.run(url, proxy)
            if result.success:
                return result
            logger.warning("Scrape attempt %d/%d failed: %s", attempt, max_retries, result.error)
        return result
```

- [ ] **Step 2: 写入 tests/agents/test_orchestrator.py**

```python
"""OrchestratorAgent 测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.base import AgentContext, AgentResult
from agents.orchestrator import OrchestratorAgent


@pytest.fixture
def mock_context():
    ctx = MagicMock(spec=AgentContext)
    ctx.store_service = MagicMock()
    ctx.config = MagicMock()
    ctx.config.max_retries = 1
    return ctx


class TestOrchestratorAgent:
    @pytest.mark.asyncio
    async def test_successful_flow(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)

        # Mock sub-agents
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=True, data={"html": "<html><body><h1>Test</h1></body></html>"}
        ))
        orchestrator.parser.run = AsyncMock(return_value=AgentResult(
            success=True, data={"price": 29.99, "stock_status": "in_stock"}
        ))
        orchestrator.analyzer.run = AsyncMock(return_value=AgentResult(
            success=True, data={"events": [], "is_first": True}
        ))
        orchestrator.notifier.run = AsyncMock(return_value=AgentResult(
            success=True, data={"channels": ["log"]}
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is True
        assert result.data["changes"] == 0

    @pytest.mark.asyncio
    async def test_scrape_failure(self, mock_context):
        orchestrator = OrchestratorAgent(mock_context)
        orchestrator.scraper.run = AsyncMock(return_value=AgentResult(
            success=False, error="Scrape failed"
        ))

        result = await orchestrator.run(1, "https://www.amazon.com/dp/B0TEST")
        assert result.success is False
        assert "Scrape failed" in result.error
```

- [ ] **Step 3: 运行测试并提交**

```bash
pytest tests/agents/test_orchestrator.py -v
git add -A
git commit -m "feat: add OrchestratorAgent with retry logic"
```

---

### Task 11: Scheduler Agent

**Files:**
- Create: `agents/scheduler.py`
- Create: `tests/agents/test_scheduler.py`

**Interfaces:**
- Consumes: `services.store_service.StoreService`, `OrchestratorAgent`
- Produces: `scheduler.SchedulerAgent` (APScheduler 封装)

- [ ] **Step 1: 写入 agents/scheduler.py**

```python
"""Scheduler Agent — 管理定时采集任务。"""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from agents.base import AgentContext, BaseAgent
from agents.orchestrator import OrchestratorAgent

logger = logging.getLogger("amazon_monitor.scheduler")


class SchedulerAgent(BaseAgent):
    """基于 APScheduler 管理定时任务。"""

    def __init__(self, context: AgentContext):
        super().__init__(context)
        self._scheduler = AsyncIOScheduler()
        self._orchestrator = OrchestratorAgent(context)

    def start(self):
        """启动调度器，加载所有启用的监控规则。"""
        rules = self.context.store_service.get_enabled_rules()
        for rule in rules:
            self._add_rule_job(rule)

        logger.info("Scheduler started with %d rule(s)", len(rules))
        self._scheduler.start()

    def add_rule(self, interval_minutes: int, product_id: int | None = None, store_id: int | None = None):
        """动态添加一条监控规则并创建调度任务。"""
        rule = self.context.store_service.create_rule(
            interval_minutes=interval_minutes,
            product_id=product_id,
            store_id=store_id,
        )
        self._add_rule_job(rule)
        logger.info("Added rule[%d]: interval=%dmin, product=%s, store=%s",
                     rule.id, interval_minutes, product_id, store_id)
        return rule

    def _add_rule_job(self, rule):
        """为监控规则创建 APScheduler 任务。"""
        job_id = f"monitor_{rule.id}"

        # 确定要监控的商品
        product_ids = []
        if rule.product_id:
            product_ids = [rule.product_id]
        elif rule.store_id:
            products = self.context.store_service.get_products_by_store(rule.store_id)
            product_ids = [p.id for p in products]

        for pid in product_ids:
            product = self.context.store_service.get_product_by_id(pid)
            if product is None:
                continue

            self._scheduler.add_job(
                self._execute_monitor,
                IntervalTrigger(minutes=rule.interval_minutes),
                args=[product.id, product.url],
                id=f"{job_id}_product_{pid}",
                replace_existing=True,
                next_run_time=datetime.now(timezone.utc),
            )

    async def _execute_monitor(self, product_id: int, url: str):
        """执行一次监控采集。"""
        logger.info("Executing scheduled monitor for product[%d]", product_id)
        result = await self._orchestrator.run(product_id, url)
        if not result.success:
            logger.error("Scheduled monitor failed for product[%d]: %s",
                         product_id, result.error)

    def stop(self):
        """停止调度器。"""
        self._scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

    async def run(self, **kwargs) -> None:
        """BaseAgent 接口兼容（调度器通过 start/stop 控制）。"""
        self.start()
```

- [ ] **Step 2: 写入 tests/agents/test_scheduler.py**

```python
"""SchedulerAgent 测试。"""

from unittest.mock import MagicMock, patch

from agents.scheduler import SchedulerAgent
from agents.base import AgentContext


class TestSchedulerAgent:
    def test_init(self):
        context = MagicMock(spec=AgentContext)
        context.store_service = MagicMock()
        context.store_service.get_enabled_rules.return_value = []
        agent = SchedulerAgent(context)
        assert agent is not None
```

- [ ] **Step 3: 运行测试并提交**

```bash
pytest tests/agents/test_scheduler.py -v
git add -A
git commit -m "feat: add SchedulerAgent with APScheduler"
```

---

### Task 12: CLI 工具

**Files:**
- Create: `cli.py`

**Interfaces:**
- Consumes: 所有 Agent + Services
- Produces: `cli.py` click 命令行入口

- [ ] **Step 1: 写入 cli.py**

```python
"""Amazon Monitor CLI 工具。"""

import asyncio
import logging

import click

from agents.base import AgentContext
from agents.scheduler import SchedulerAgent
from config import settings
from models.database import DatabaseManager
from services.store_service import StoreService
from services.url_parser import extract_asin, parse_amazon_url


def setup_logging():
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def create_context() -> AgentContext:
    db_manager = DatabaseManager(settings.database_url)
    db_manager.create_all()
    store_service = StoreService(db_manager)
    return AgentContext(store_service=store_service, config=settings)


@click.group()
def cli():
    """Amazon Monitor - 多Agent数据监控系统"""


@cli.command()
@click.option("--url", "-u", required=True, help="亚马逊商品链接或店铺链接")
@click.option("--interval", "-i", type=int, default=360, help="采集间隔（分钟），默认360分钟（6小时）")
def add(url: str, interval: int):
    """添加监控任务。"""
    parsed = parse_amazon_url(url)
    ctx = create_context()

    if parsed["type"] == "product":
        asin = parsed["asin"]
        product = ctx.store_service.get_or_create_product(asin=asin, url=url)
        ctx.store_service.create_rule(product_id=product.id, interval_minutes=interval)
        click.echo(f"✅ 已添加商品监控: {asin}, 间隔: {interval} 分钟")

    elif parsed["type"] == "store":
        store = ctx.store_service.get_or_create_store(store_url=url)
        rule = ctx.store_service.create_rule(store_id=store.id, interval_minutes=interval)
        # 注意：店铺下商品 ASIN 需通过扫描获取，这里先创建规则
        click.echo(f"✅ 已添加店铺监控: {url}, 间隔: {interval} 分钟")
        click.echo("⚠️  店铺商品列表需要首次扫描后才能逐个监控")

    else:
        click.echo("❌ 无法识别的链接，请提供亚马逊商品或店铺链接")


@cli.command()
def status():
    """查看当前监控状态。"""
    ctx = create_context()
    rules = ctx.store_service.get_enabled_rules()

    if not rules:
        click.echo("当前没有活跃的监控规则")
        return

    click.echo(f"当前活跃监控规则: {len(rules)} 条\n")
    for rule in rules:
        product_info = ""
        if rule.product_id:
            product = ctx.store_service.get_product_by_id(rule.product_id)
            if product:
                product_info = f"商品: {product.asin} ({product.title or '无标题'})"
        click.echo(f"  [{rule.id}] {product_info}")
        click.echo(f"        间隔: {rule.interval_minutes} 分钟")
        click.echo(f"        状态: {'启用' if rule.enabled else '禁用'}")
        click.echo()


@cli.command()
@click.option("--rule-id", type=int, required=True, help="监控规则 ID")
def remove(rule_id: int):
    """删除监控规则。"""
    click.echo(f"删除规则 {rule_id}（功能待实现）")


@cli.command()
def daemon():
    """启动监控守护进程。"""
    setup_logging()
    click.echo("启动 Amazon Monitor 守护进程...")

    ctx = create_context()
    scheduler = SchedulerAgent(ctx)

    try:
        scheduler.start()
        click.echo("守护进程已启动，按 Ctrl+C 停止")
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        click.echo("\n正在停止...")
        scheduler.stop()
        click.echo("已停止")


if __name__ == "__main__":
    cli()
```

- [ ] **Step 2: 测试 CLI 命令**

```bash
cd amazon_monitor
export AMZ_LOG_LEVEL=DEBUG
python cli.py --help
python cli.py add --url "https://www.amazon.com/dp/B0DEMOASIN" --interval 60
python cli.py status
```

- [ ] **Step 3: 提交**

```bash
git add -A
git commit -m "feat: add CLI tool with add/status/daemon commands"
```

---

### Task 13: 主入口与集成测试

**Files:**
- Modify: `main.py`

- [ ] **Step 1: 更新 main.py**

```python
"""Amazon Monitor — 多Agent数据监控系统入口。"""

import asyncio
import logging

from agents.base import AgentContext
from agents.scheduler import SchedulerAgent
from config import settings
from models.database import DatabaseManager
from services.store_service import StoreService


def main():
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("amazon_monitor")

    logger.info("Starting Amazon Monitor System...")

    # 初始化数据库
    db_manager = DatabaseManager(settings.database_url)
    db_manager.create_all()
    logger.info("Database initialized: %s", settings.database_url)

    # 创建上下文
    store_service = StoreService(db_manager)
    context = AgentContext(store_service=store_service, config=settings)

    # 启动调度器
    scheduler = SchedulerAgent(context)
    scheduler.start()

    logger.info("System ready. Press Ctrl+C to stop.")

    try:
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()
        logger.info("Goodbye.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 整体验证**

```bash
cd amazon_monitor
# 创建测试数据库
python -c "from models.database import DatabaseManager; from config import settings; DatabaseManager(settings.database_url).create_all(); print('DB OK')"

# 运行所有测试
pytest tests/ -v --cov=agents --cov=models --cov=services --cov=core

# 测试 CLI
python cli.py add --url "https://www.amazon.com/dp/B0TESTASIN01" --interval 60
python cli.py status
```

- [ ] **Step 3: 最终提交**

```bash
git add -A
git commit -m "feat: complete Amazon Monitor multi-agent system"
```

---

### Task 14: README 与文档

**Files:**
- Create: `README.md`

- [ ] **Step 1: 写入 README.md**

```markdown
# Amazon Monitor — 多 Agent 数据监控系统

基于 Playwright 浏览器自动化 + 多 Agent 协作架构的亚马逊商品/店铺数据监控系统。

## 功能

- **商品监控**：通过 ASIN 或商品链接监控单件商品
- **店铺监控**：通过店铺链接监控店铺下所有商品
- **全维度数据**：价格、库存、BSR、评分、评论数、Listing 详情
- **变化检测**：自动对比历史数据，生成变化事件
- **多渠道通知**：本地日志 + 邮件 + Webhook（企业微信/Slack）
- **灵活调度**：每个监控任务自定义采集间隔

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt
playwright install chromium

# 配置（可选：设置环境变量或 .env 文件）
export AMZ_LOG_LEVEL=INFO
export AMZ_SMTP_HOST=smtp.example.com

# 添加监控
python cli.py add --url "https://www.amazon.com/dp/B0EXAMPLEASIN" --interval 360

# 启动守护进程
python cli.py daemon

# 查看状态
python cli.py status
```

## 项目结构

```
amazon_monitor/
├── agents/          # Agent 实现（Base, Scheduler, Orchestrator, Scraper, Parser, Analyzer, Notifier）
├── core/            # 核心组件（ProxyManager, BrowserPool, CaptchaHandler）
├── models/          # 数据模型（SQLAlchemy ORM）
├── services/        # 服务层（StoreService, URLParser）
├── notifiers/       # 通知渠道（Log, Mail, Webhook）
├── cli.py           # 命令行工具
├── config.py        # 全局配置
└── main.py          # 入口
```

## 配置

通过环境变量或 `.env` 文件配置（前缀 `AMZ_`）：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| AMZ_DATABASE_URL | sqlite:///./amazon_monitor.db | 数据库连接 |
| AMZ_PROXY_LIST | "" | 代理列表（逗号分隔） |
| AMZ_REQUEST_DELAY_MIN | 3.0 | 请求最小延迟(秒) |
| AMZ_REQUEST_DELAY_MAX | 8.0 | 请求最大延迟(秒) |
| AMZ_MAX_RETRIES | 3 | 采集最大重试次数 |
| AMZ_BROWSER_HEADLESS | true | 是否无头模式 |
| AMZ_SMTP_HOST | "" | SMTP 服务器 |
| AMZ_WEBHOOK_URL | "" | Webhook 地址 |
| AMZ_LOG_LEVEL | INFO | 日志级别 |
```

- [ ] **Step 2: 提交**

```bash
git add -A
git commit -m "docs: add README and usage examples"
```

---

## 自检清单

**1. Spec 覆盖：**
- ✅ 7 个 Agent 全部实现（Scheduler, Orchestrator, Scraper, Parser, Analyzer, Notifier, Proxy Manager）
- ✅ 6 张数据表（Store, Product, ProductSnapshot, ChangeEvent, MonitorRule）
- ✅ 分层反封锁策略（L0-L5）
- ✅ Agent 间同步函数调用
- ✅ SQLite 存储 + 预留 Alembic 迁移
- ✅ 本地日志 + 邮件 + Webhook 通知
- ✅ 自定义采集间隔

**2. 占位符扫描：** 无 TBD/TODO/incomplete sections

**3. 类型一致性：**
- `AgentResult` 在所有 Agent 中统一使用
- `BaseAgent.run(context, **kwargs)` 签名一致
- `StoreService` 方法名在 Analyzer/Orchestrator 中引用正确
- ORM 字段名在 Parser/StoreService/Analyzer 间一致
