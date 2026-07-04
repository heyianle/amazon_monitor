### Task 1: 椤圭洰鑴氭墜鏋朵笌閰嶇疆

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `main.py` (鍗犱綅鍏ュ彛)
- Create: `agents/__init__.py`
- Create: `core/__init__.py`
- Create: `models/__init__.py`
- Create: `services/__init__.py`
- Create: `notifiers/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

**Interfaces:**
- Consumes: (鏃?鈥?绗竴涓换鍔?
- Produces: `config.Settings` dataclass锛堝叏灞€閰嶇疆锛夛紝椤圭洰楠ㄦ灦

- [ ] **Step 1: 鍒涘缓椤圭洰鐩綍缁撴瀯**

```bash
mkdir -p amazon_monitor/agents amazon_monitor/core amazon_monitor/models amazon_monitor/services amazon_monitor/notifiers amazon_monitor/tests
```

- [ ] **Step 2: 鍐欏叆 requirements.txt**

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

- [ ] **Step 3: 鍐欏叆 config.py**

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

- [ ] **Step 4: 鍐欏叆鎵€鏈?`__init__.py`**

鍚?`__init__.py` 鍧囦负绌烘枃浠讹紙鍖呮爣璇嗭級銆?
- [ ] **Step 5: 鍐欏叆 main.py锛堝崰浣嶏級**

```python
"""Amazon Monitor 鈥?Multi-Agent Data Monitoring System."""

if __name__ == "__main__":
    print("Amazon Monitor System")
    print("Use 'python cli.py --help' for available commands.")
```

- [ ] **Step 6: 鍐欏叆 tests/conftest.py**

```python
"""pytest 鍏变韩閰嶇疆銆?""

import pytest


@pytest.fixture
def sample_product_url() -> str:
    return "https://www.amazon.com/dp/B0EXAMPLEASIN"


@pytest.fixture
def sample_asin() -> str:
    return "B0EXAMPLEASIN"
```

- [ ] **Step 7: 鍒濆鍖?git 浠撳簱骞舵彁浜?*

```bash
git init
git add .
git commit -m "chore: initial project scaffold"
```

---
