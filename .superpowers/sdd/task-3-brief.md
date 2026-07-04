### Task 3: 鍩虹鏈嶅姟灞?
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

- [ ] **Step 1: 鍐欏叆 services/url_parser.py**

```python
"""浜氶┈閫婇摼鎺ヨВ鏋愭湇鍔°€?""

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
    """浠庝簹椹€婂晢鍝侀摼鎺ヤ腑鎻愬彇 ASIN銆?""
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
    """浠庡簵閾洪摼鎺ヤ腑鎻愬彇 store ID銆?""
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
    """浠庡崠瀹堕〉闈㈡彁鍙?seller ID銆?""
    match = re.search(r"seller=([A-Z0-9]+)", url)
    if match:
        return match.group(1)
    return None


def is_amazon_domain(url: str) -> bool:
    """妫€鏌ユ槸鍚︿负浜氶┈閫婂煙鍚嶃€?""
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    return any(hostname.endswith(d) for d in AMAZON_DOMAINS)


def parse_amazon_url(url: str) -> dict:
    """瑙ｆ瀽浜氶┈閫婇摼鎺ワ紝杩斿洖缁撴瀯鍖栫殑 URL 淇℃伅銆?
    Returns:
        dict: {type, asin, store_id, seller_id, domain}
        type 涓?"product" / "store" / "seller" / "unknown"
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

- [ ] **Step 2: 鍐欏叆 tests/services/test_url_parser.py**

```python
"""URL 瑙ｆ瀽鍣ㄦ祴璇曘€?""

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

- [ ] **Step 3: 鍐欏叆 services/store_service.py**

```python
"""鏁版嵁搴撹鍐欐搷浣滃皝瑁呫€?""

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
    """鏁版嵁璁块棶鏈嶅姟锛屽皝瑁呮墍鏈夋暟鎹簱鎿嶄綔銆?""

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

- [ ] **Step 4: 鍐欏叆 tests/services/test_store_service.py**

```python
"""StoreService 娴嬭瘯銆?""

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

        # 閲嶅鑾峰彇搴旇繑鍥炲悓涓€璁板綍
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

- [ ] **Step 5: 杩愯娴嬭瘯骞舵彁浜?*

```bash
pytest tests/services/ -v
git add -A
git commit -m "feat: add URL parser and store service"
```

---
