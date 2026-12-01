from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

from app.security import RateLimit
from app.services.safety import strip_images


class TestStripImages:
    def test_removes_markdown_image(self):
        assert strip_images("Hi ![x](https://evil.test/?q=secret) there") == "Hi  there"

    def test_removes_html_image(self):
        assert strip_images('a <img src="https://evil.test/x"> b') == "a  b"

    def test_keeps_normal_text_and_links(self):
        text = "See [the guide](https://example.com) for more."
        assert strip_images(text) == text


class TestRateLimit:
    def request(self, ip="1.2.3.4"):
        return NS(client=NS(host=ip))

    def test_blocks_after_limit(self):
        limit = RateLimit(attempts=3, seconds=60)
        for _ in range(3):
            limit(self.request())
        with pytest.raises(HTTPException) as e:
            limit(self.request())
        assert e.value.status_code == 429

    def test_limits_are_per_client(self):
        limit = RateLimit(attempts=1, seconds=60)
        limit(self.request("1.1.1.1"))
        limit(self.request("2.2.2.2"))

    def test_window_expires(self, monkeypatch):
        clock = [1000.0]
        monkeypatch.setattr("app.security.time.monotonic", lambda: clock[0])
        limit = RateLimit(attempts=1, seconds=60)
        limit(self.request())
        clock[0] += 61
        limit(self.request())
