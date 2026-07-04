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
