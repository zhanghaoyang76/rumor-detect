import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo


LOCAL_TIMEZONE = ZoneInfo("Asia/Shanghai")


def _localize(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=LOCAL_TIMEZONE)
    return value.astimezone(LOCAL_TIMEZONE)


def parse_publish_time(
    value: str,
    *,
    now: datetime | None = None,
) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None

    reference = _localize(now or datetime.now(LOCAL_TIMEZONE))
    relative_match = re.fullmatch(r"(\d+)\s*分钟前", text)
    if relative_match:
        return reference - timedelta(minutes=int(relative_match.group(1)))
    if text == "刚刚":
        return reference
    if text.startswith("今天"):
        clock = re.search(r"(\d{1,2}):(\d{2})", text)
        if clock:
            return reference.replace(
                hour=int(clock.group(1)),
                minute=int(clock.group(2)),
                second=0,
                microsecond=0,
            )

    localized_rfc = re.fullmatch(
        r"[^,]+,\s*(\d{1,2})\s+(\d{1,2})月\s+(\d{4})\s+"
        r"(\d{1,2}):(\d{2}):(\d{2})\s+GMT",
        text,
    )
    if localized_rfc:
        day, month, year, hour, minute, second = map(
            int,
            localized_rfc.groups(),
        )
        return datetime(
            year,
            month,
            day,
            hour,
            minute,
            second,
            tzinfo=ZoneInfo("UTC"),
        ).astimezone(LOCAL_TIMEZONE)

    normalized = (
        text.replace("年", "-")
        .replace("月", "-")
        .replace("日", " ")
        .replace("/", "-")
        .strip()
    )
    candidates = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%a %b %d %H:%M:%S %z %Y",
    )
    for pattern in candidates:
        try:
            return _localize(datetime.strptime(normalized, pattern))
        except ValueError:
            continue

    try:
        return _localize(datetime.fromisoformat(normalized))
    except ValueError:
        pass

    try:
        return _localize(parsedate_to_datetime(text))
    except (TypeError, ValueError, OverflowError):
        return None


def is_within_recent_hours(
    value: str,
    *,
    now: datetime | None = None,
    hours: int = 72,
) -> bool:
    reference = _localize(now or datetime.now(LOCAL_TIMEZONE))
    published = parse_publish_time(value, now=reference)
    if published is None or published > reference:
        return False
    return published >= reference - timedelta(hours=hours)
