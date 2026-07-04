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
