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
        r"/dp/([A-Z0-9]{10,})",
        r"/product/([A-Z0-9]{10,})",
        r"/gp/product/([A-Z0-9]{10,})",
        r"ASIN=([A-Z0-9]{10,})",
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
