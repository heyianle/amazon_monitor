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
