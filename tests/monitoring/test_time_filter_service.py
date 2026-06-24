from datetime import datetime
from zoneinfo import ZoneInfo

from monitoring.services.time_filter_service import (
    is_within_recent_hours,
    parse_publish_time,
)


NOW = datetime(2026, 6, 23, 12, 0, tzinfo=ZoneInfo("Asia/Shanghai"))


def test_parses_rfc_iso_and_chinese_publish_times():
    assert parse_publish_time("Mon, 22 Jun 2026 08:00:00 GMT")
    assert parse_publish_time("2026-06-22T18:30:00+08:00")
    assert parse_publish_time("2026年06月21日 13:00")
    assert parse_publish_time("周日, 21 6月 2026 20:53:00 GMT")


def test_recent_window_accepts_only_previous_72_hours():
    assert is_within_recent_hours("2026-06-20 12:01", now=NOW)
    assert not is_within_recent_hours("2026-06-20 11:59", now=NOW)
    assert not is_within_recent_hours("", now=NOW)
    assert not is_within_recent_hours("无法识别", now=NOW)
    assert not is_within_recent_hours("2026-06-24 12:00", now=NOW)
    assert is_within_recent_hours(
        "周日, 21 6月 2026 20:53:00 GMT",
        now=NOW,
    )
