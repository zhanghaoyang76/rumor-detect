from monitoring.repositories.raw_item_repository import RawItemRepository


def test_raw_pool_persists_recent_weather_article_and_updates_status(
    session_factory,
):
    with session_factory() as session:
        repo = RawItemRepository(session)
        row = repo.create(
            title="未来三天局地降雨增多",
            summary="部分文章称暴雨会连续持续一个月",
            content="部分文章称暴雨会连续持续一个月。",
            platform="综合新闻文章",
            publish_url="https://example.com/weather-1",
            publish_time="2026-06-23T08:00:00+08:00",
            content_fingerprint="raw-weather-1",
            matched_keywords=["暴雨", "降雨"],
            suspicious_score=3,
        )
        repo.mark(row, status="candidate", reason="本地可疑表达命中")
        session.flush()

        saved = repo.get(row.id)
        assert saved.screening_status == "candidate"
        assert saved.screening_reason == "本地可疑表达命中"
        assert saved.suspicious_score == 3


def test_raw_pool_deduplicates_url_or_fingerprint(session_factory):
    with session_factory() as session:
        repo = RawItemRepository(session)
        repo.create(
            title="暴雨消息",
            summary="",
            content="暴雨将持续。",
            platform="测试",
            publish_url="https://example.com/duplicate",
            publish_time="2026-06-23",
            content_fingerprint="same-fingerprint",
            matched_keywords=["暴雨"],
            suspicious_score=3,
        )
        session.flush()

        assert repo.exists(
            "https://example.com/duplicate",
            "different-fingerprint",
        )
        assert repo.exists("", "same-fingerprint")
