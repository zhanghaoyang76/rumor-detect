import json
from pathlib import Path

from monitoring.collectors.weibo_public import (
    WeiboPublicCollector,
    is_access_restricted_status,
    is_non_json_restriction,
)


FIXTURE = (
    Path(__file__).parents[1]
    / "fixtures"
    / "monitoring"
    / "weibo_public.json"
)


def test_parses_public_weibo_posts_and_skips_missing_time_cards():
    collector = WeiboPublicCollector()

    items = collector.parse(json.loads(FIXTURE.read_text(encoding="utf-8")))

    assert len(items) == 1
    assert items[0].platform == "微博公开内容"
    assert items[0].publish_time == "Mon Jun 22 08:00:00 +0800 2026"
    assert items[0].publish_url.endswith("/1234567890123456")
    assert "人工增雨" in items[0].summary
    assert "<p>" not in items[0].summary


def test_weibo_432_response_is_treated_as_access_restriction():
    assert is_access_restricted_status(432)


def test_weibo_html_response_is_treated_as_access_restriction():
    assert is_non_json_restriction("text/html", "<html>passport login</html>")
    assert is_non_json_restriction("application/json", "")
