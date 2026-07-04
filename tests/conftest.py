"""pytest 共享配置。"""

import pytest


@pytest.fixture
def sample_product_url() -> str:
    return "https://www.amazon.com/dp/B0EXAMPLEASIN"


@pytest.fixture
def sample_asin() -> str:
    return "B0EXAMPLEASIN"
