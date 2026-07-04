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
        assert extract_asin("https://example.com/some-page") is None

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
